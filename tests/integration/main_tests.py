import pytest
import os
import tempfile
import shutil
from unittest.mock import patch, MagicMock, AsyncMock
import sys

# Adiciona o diretório raiz ao path para importar módulos
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import main as main

from main import (
    data_ingestion,
    DocumentProcessor,
    router_node,
    extraction_node,
    app,
    extract_text_ocr
)


class TestDataIngestion:
    """Testes para a função data_ingestion"""

    def setup_method(self):
        """Configura diretório temporário para testes"""
        self.test_dir = tempfile.mkdtemp()
        self.raw_dir = os.path.join(self.test_dir, "data", "raw")
        os.makedirs(self.raw_dir, exist_ok=True)

        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)

    def teardown_method(self):
        """Limpa diretório temporário"""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)

    @patch('main.extract_text_ocr')
    def test_data_ingestion_with_pdfs(self, mock_ocr):
        """Testa data_ingestion com arquivos PDF"""
        # Cria arquivos PDF mock
        pdf1 = os.path.join("data", "raw", "test1.pdf")
        pdf2 = os.path.join("data", "raw", "test2.pdf")

        with open(pdf1, 'w') as f:
            f.write("mock pdf content")
        with open(pdf2, 'w') as f:
            f.write("mock pdf content")

        # Mock OCR responses
        mock_ocr.side_effect = ["Texto do PDF 1", "Texto do PDF 2"]

        result = data_ingestion()

        assert len(result) == 2
        
        # Verifica que ambos os arquivos estão presentes (ordem pode variar)
        sources = [doc["source"] for doc in result]
        texts = [doc["text"] for doc in result]
        
        assert pdf1 in sources
        assert pdf2 in sources
        assert "Texto do PDF 1" in texts
        assert "Texto do PDF 2" in texts

        # Verifica chamadas do OCR
        assert mock_ocr.call_count == 2

    @patch('main.extract_text_ocr')
    def test_data_ingestion_empty_ocr(self, mock_ocr):
        """Testa data_ingestion quando OCR retorna texto vazio"""
        pdf_file = os.path.join("data", "raw", "test.pdf")
        with open(pdf_file, 'w') as f:
            f.write("mock pdf")

        mock_ocr.return_value = ""  # OCR falha

        with patch('main.logging.error') as mock_error:
            result = data_ingestion()

            assert len(result) == 1
            assert result[0]["text"] == ""
            assert result[0]["source"] == pdf_file
            
            # Verifica que logging.error foi chamado
            mock_error.assert_called_once_with("OCR falhou: %s", pdf_file)

    @patch('main.extract_text_ocr')
    def test_data_ingestion_ocr_exception(self, mock_ocr):
        """Testa data_ingestion quando OCR lança exceção"""
        pdf_file = os.path.join("data", "raw", "test.pdf")
        with open(pdf_file, 'w') as f:
            f.write("mock pdf")

        mock_ocr.side_effect = Exception("OCR failed")

        result = data_ingestion()

        # Deve retornar lista vazia quando há erro
        assert len(result) == 0

    def test_data_ingestion_no_pdfs(self):
        """Testa data_ingestion sem arquivos PDF"""
        with patch('main.logging.warning') as mock_warning:
            result = data_ingestion()

            assert result == []
            mock_warning.assert_called_once_with("Nenhum arquivo PDF encontrado em data/raw")


class TestDocumentProcessor:
    """Testes para a classe DocumentProcessor"""

    def setup_method(self):
        """Configura processor para testes"""
        self.mock_chain = AsyncMock()
        self.mock_chain.ainvoke = AsyncMock(return_value={"fornecedor": "Empresa XYZ", "cnpj": "12.345.678/0001-95"})
        self.processor = DocumentProcessor(self.mock_chain)

    @pytest.mark.asyncio
    async def test_process_with_good_adapter_result(self):
        """Testa process quando adapter consegue extrair dados"""
        text = "Fornecedor: Empresa XYZ\nCNPJ: 12.345.678/0001-95\nData: 15/03/2024\nValor Total: R$ 1.500,00"
        classification = "Nota Fiscal"
        requirements = "requirements text"

        # Mock config
        config = MagicMock()

        result, fallback_used = await self.processor.process(text, classification, requirements, config)

        # Deve retornar resultado do adapter (não do LLM)
        assert result is not None
        assert isinstance(result, dict)
        assert not fallback_used
        assert "fornecedor" in result
        assert result["fornecedor"] == "Fornecedor: Empresa XYZ"

    @pytest.mark.asyncio
    async def test_process_with_fallback_to_llm(self):
        """Testa process quando adapter falha e usa LLM"""
        text = "Texto sem dados estruturados"
        classification = "Nota Fiscal"
        requirements = "Nota Fiscal requirements"

        # Mock chain para fallback
        self.mock_chain.ainvoke = AsyncMock(return_value={"fornecedor": "LLM Extracted"})

        config = MagicMock()

        result, fallback_used = await self.processor.process(text, classification, requirements, config)

        # Deve chamar o LLM
        self.mock_chain.ainvoke.assert_called_once()
        assert fallback_used
        assert result == {"fornecedor": "LLM Extracted"}

    @pytest.mark.asyncio
    async def test_process_invalid_classification(self):
        """Testa process com classificação inválida"""
        result, fallback_used = await self.processor.process("text", "Invalid Classification", "reqs", MagicMock())

        assert result is None
        assert not fallback_used


class TestGraphNodes:
    """Testes para os nós do grafo de processamento"""

    @pytest.mark.asyncio
    async def test_router_node(self):
        """Testa nó de roteamento"""
        mock_router = MagicMock()
        mock_router.ainvoke = AsyncMock(return_value={"classification": "Nota Fiscal"})

        with patch('main.router', mock_router):
            state = {"file": "test content", "requirements": {}}
            config = MagicMock()

            result = await router_node(state, config)

            assert result["classification"]["classification"] == "Nota Fiscal"
            mock_router.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_extraction_node_classified(self):
        """Testa nó de extração com documento classificado"""
        mock_processor = MagicMock()
        mock_processor.process = AsyncMock(return_value=({"extracted": "data"}, False))

        with patch('main.DocumentProcessor', return_value=mock_processor), \
             patch('main.save.save_classification_json') as mock_save:

            state = {
                "file": "test content",
                "classification": {"classification": "Nota Fiscal"}
            }
            config = MagicMock()

            result = await extraction_node(state, config)

            assert result["resposta"] == {"extracted": "data"}
            mock_save.assert_called_once_with({"extracted": "data"}, "Nota Fiscal")

    @pytest.mark.asyncio
    async def test_extraction_node_updates_metrics(self):
        """Testa que métricas de fallback e total são atualizadas"""
        mock_processor = MagicMock()
        mock_processor.process = AsyncMock(return_value=({"extracted": "data"}, True))

        with patch('main.DocumentProcessor', return_value=mock_processor), \
             patch('main.save.save_classification_json') as mock_save, \
             patch.dict('main.metrics', {"fallback": 0, "total": 0, "fallback_rate": 0.0}):

            state = {
                "file": "test content",
                "classification": {"classification": "Nota Fiscal"}
            }
            config = MagicMock()

            result = await extraction_node(state, config)

            assert result["resposta"] == {"extracted": "data"}
            assert mock_save.called
            assert main.metrics["total"] == 1
            assert main.metrics["fallback"] == 1
            assert main.metrics["fallback_rate"] == 0.0

    @pytest.mark.asyncio
    async def test_extraction_node_unclassified(self):
        """Testa nó de extração com documento não classificado"""
        state = {
            "file": "test content",
            "classification": {"classification": "Não Classificado"}
        }
        config = MagicMock()

        result = await extraction_node(state, config)

        assert result == {}


class TestIntegration:
    """Testes de integração do fluxo completo"""

    def setup_method(self):
        """Configura ambiente de teste"""
        self.test_dir = tempfile.mkdtemp()
        self.raw_dir = os.path.join(self.test_dir, "data", "raw")
        self.converted_dir = os.path.join(self.test_dir, "data", "converted")
        os.makedirs(self.raw_dir, exist_ok=True)
        os.makedirs(self.converted_dir, exist_ok=True)

        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)

    def teardown_method(self):
        """Limpa ambiente de teste"""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)

    @pytest.mark.asyncio
    async def test_full_pipeline_with_mock_data(self):
        """Testa pipeline completo com dados mock"""
        # Cria PDF mock
        pdf_file = os.path.join("data", "raw", "test.pdf")
        with open(pdf_file, 'w') as f:
            f.write("mock pdf")

        # Mock OCR
        with patch('main.extract_text_ocr', return_value="Fornecedor: Empresa Teste\nCNPJ: 12.345.678/0001-95"):

            # Mock LLM responses
            mock_classification = {"classification": "Nota Fiscal"}

            with patch('main.router') as mock_router, \
                 patch('main.extract_chain') as mock_extract:

                mock_router.ainvoke = AsyncMock(return_value=mock_classification)
                mock_extract.ainvoke = AsyncMock(return_value={"fornecedor": "Empresa Teste"})

                # Executa pipeline
                documents = data_ingestion()

                for doc in documents:
                    await app.ainvoke({"file": doc["text"], "requirements": "test requirements"})

                # Verifica que os mocks foram chamados
                assert mock_router.ainvoke.called
                assert mock_extract.ainvoke.called

    @pytest.mark.asyncio
    async def test_error_handling_in_pipeline(self):
        """Testa tratamento de erros no pipeline"""
        # Mock documento com erro
        with patch('main.extract_text_ocr', side_effect=Exception("OCR Error")):

            documents = data_ingestion()

            # Deve lidar com erro gracefully
            assert len(documents) == 0

            # Pipeline deve funcionar mesmo com documentos vazios
            await app.ainvoke({"file": "", "requirements": "test"})

    @pytest.mark.asyncio
    async def test_main_warns_on_high_fallback_rate(self):
        """Testa que warning é emitido ao final quando taxa de fallback é alta"""
        # Cria PDF mock
        pdf_file = os.path.join("data", "raw", "test.pdf")
        with open(pdf_file, 'w') as f:
            f.write("mock pdf")

        # Mock OCR
        with patch('main.extract_text_ocr', return_value="Fornecedor: Empresa Teste\nCNPJ: 12.345.678/0001-95"):

            # Mock LLM responses - sempre fallback
            mock_classification = {"classification": "Nota Fiscal"}

            with patch('main.router') as mock_router, \
                 patch('main.extract_chain') as mock_extract, \
                 patch('main.logging.warning') as mock_warning:

                mock_router.ainvoke = AsyncMock(return_value=mock_classification)
                mock_extract.ainvoke = AsyncMock(return_value={"fornecedor": "Empresa Teste"})

                # Resetar métricas
                main.metrics["fallback"] = 0
                main.metrics["total"] = 0
                main.metrics["fallback_rate"] = 0.0

                # Chamar a função main() diretamente para testar o cálculo da taxa
                await main.main()

                # Verificar se o warning foi chamado
                mock_warning.assert_called_with(
                    "Taxa de fallback alta: %.2f. A acurácia está baixa e o modelo precisa ser revisto.",
                    1.0
                )


class TestOCRFunction:
    """Testes para a função extract_text_ocr"""

    @patch('main.convert_from_path')
    @patch('main.pytesseract.image_to_string')
    def test_extract_text_ocr_success(self, mock_tesseract, mock_convert):
        """Testa OCR bem-sucedido"""
        # Mock imagem
        mock_image = MagicMock()
        mock_convert.return_value = [mock_image]

        # Mock texto extraído
        mock_tesseract.return_value = "Texto extraído do OCR"

        result = extract_text_ocr("test.pdf")

        assert result == "Texto extraído do OCR"
        mock_convert.assert_called_once_with("test.pdf")
        mock_tesseract.assert_called_once_with(mock_image, lang="por")

    @patch('main.convert_from_path')
    def test_extract_text_ocr_multiple_pages(self, mock_convert):
        """Testa OCR com múltiplas páginas"""
        with patch('main.pytesseract.image_to_string') as mock_tesseract:
            mock_tesseract.side_effect = ["Página 1", "Página 2"]

            mock_images = [MagicMock(), MagicMock()]
            mock_convert.return_value = mock_images

            result = extract_text_ocr("test.pdf")

            assert result == "Página 1Página 2"
            assert mock_tesseract.call_count == 2

    @patch('main.convert_from_path')
    def test_extract_text_ocr_empty_result(self, mock_convert):
        """Testa OCR que retorna texto vazio"""
        mock_convert.return_value = []

        with patch('main.pytesseract.image_to_string', return_value=""):
            result = extract_text_ocr("test.pdf")

            assert result == ""