import pytest
import json
import os
import tempfile
import shutil
import sys

# Adiciona o diretório raiz ao path para importar módulos
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.save_json import save_classification_json

class TestSaveClassificationJson:
    """Testes unitários para a função save_classification_json"""

    def setup_method(self):
        """Configura um diretório temporário para testes"""
        self.test_dir = tempfile.mkdtemp()
        # Mock do diretório data/converted
        self.converted_dir = os.path.join(self.test_dir, "data", "converted")
        os.makedirs(self.converted_dir, exist_ok=True)

        # Muda para o diretório de teste
        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)

    def teardown_method(self):
        """Limpa o diretório temporário após os testes"""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)

    def test_save_new_classification_dict(self):
        """Testa salvar um novo registro JSON como dicionário"""
        test_data = {"fornecedor": "Empresa XYZ", "valor": "R$ 100,00"}
        result = save_classification_json(test_data, "Nota Fiscal")

        # Verifica retorno
        assert result == test_data

        # Verifica arquivo criado
        expected_file = os.path.join("data", "converted", "nota_fiscal.json")
        assert os.path.exists(expected_file)

        # Verifica conteúdo
        with open(expected_file, 'r', encoding='utf-8') as f:
            content = json.load(f)

        assert "Nota Fiscal" in content
        assert len(content["Nota Fiscal"]) == 1
        assert content["Nota Fiscal"][0] == test_data

    def test_save_new_classification_string(self):
        """Testa salvar um novo registro JSON como string"""
        test_data = '{"fornecedor": "Empresa ABC", "valor": "R$ 200,00"}'
        result = save_classification_json(test_data, "Contrato de Prestação de Serviços")

        # Verifica retorno (deve retornar a string original)
        assert result == test_data

        # Verifica arquivo criado
        expected_file = os.path.join("data", "converted", "contrato_de_prestação_de_serviços.json")
        assert os.path.exists(expected_file)

    def test_save_invalid_json_string_raises_error(self):
        """Testa tratamento quando a string JSON é inválida"""
        invalid_data = '{"fornecedor": "Empresa ABC", valor: "R$ 200,00"}'

        with pytest.raises(json.JSONDecodeError):
            save_classification_json(invalid_data, "Contrato de Prestação de Serviços")

    def test_append_to_existing_classification(self):
        """Testa adicionar registros a uma classificação existente"""
        # Primeiro registro
        data1 = {"fornecedor": "Empresa 1"}
        save_classification_json(data1, "Nota Fiscal")

        # Segundo registro
        data2 = {"fornecedor": "Empresa 2"}
        save_classification_json(data2, "Nota Fiscal")

        # Verifica arquivo
        expected_file = os.path.join("data", "converted", "nota_fiscal.json")
        with open(expected_file, 'r', encoding='utf-8') as f:
            content = json.load(f)

        assert len(content["Nota Fiscal"]) == 2
        assert content["Nota Fiscal"][0] == data1
        assert content["Nota Fiscal"][1] == data2

    def test_special_characters_in_classification(self):
        """Testa classificações com caracteres especiais"""
        test_data = {"campo": "valor"}
        save_classification_json(test_data, "Relatório de Manutenção")

        expected_file = os.path.join("data", "converted", "relatório_de_manutenção.json")
        assert os.path.exists(expected_file)

    def test_directory_creation(self):
        """Testa criação automática de diretórios"""
        # Remove o diretório para testar criação
        shutil.rmtree(os.path.join("data", "converted"))

        test_data = {"test": "data"}
        save_classification_json(test_data, "Teste")

        expected_file = os.path.join("data", "converted", "teste.json")
        assert os.path.exists(expected_file)

    def test_file_encoding(self):
        """Testa que o arquivo é salvo com encoding UTF-8"""
        test_data = {"especial": "caractères especiais: àáâãéêíóôõúüç"}
        save_classification_json(test_data, "Teste Encoding")

        expected_file = os.path.join("data", "converted", "teste_encoding.json")
        with open(expected_file, 'r', encoding='utf-8') as f:
            content = json.load(f)

        assert content["Teste Encoding"][0]["especial"] == test_data["especial"]

    def test_json_formatting(self):
        """Testa que o JSON é formatado corretamente com indentação"""
        test_data = {"campo1": "valor1", "campo2": {"subcampo": "subvalor"}}
        save_classification_json(test_data, "Teste Formato")

        expected_file = os.path.join("data", "converted", "teste_formato.json")
        with open(expected_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Verifica indentação (deve ter quebras de linha e espaços)
        assert "\n" in content
        assert "  " in content  # indentação de 2 espaços

        # Verifica que é JSON válido
        parsed = json.loads(content)
        assert parsed["Teste Formato"][0] == test_data