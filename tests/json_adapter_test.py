import pytest
import sys
import os

# Adiciona o diretório raiz ao path para importar módulos
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from json_adapter import Adapter


class TestAdapter:
    """Testes unitários para a classe Adapter"""

    def setup_method(self):
        """Configura o adapter para cada teste"""
        self.adapter = Adapter()

    def test_adapter_initialization(self):
        """Testa inicialização do Adapter"""
        assert hasattr(self.adapter, 'parsers')
        assert isinstance(self.adapter.parsers, dict)
        assert len(self.adapter.parsers) == 3

        expected_keys = ["Nota Fiscal", "Contrato de Prestação de Serviços", "Relatório de Manutenção"]
        assert all(key in self.adapter.parsers for key in expected_keys)

    def test_parse_method_with_valid_classification(self):
        """Testa método parse com classificação válida"""
        text = "Fornecedor: Empresa XYZ\nCNPJ: 12.345.678/0001-90\nData: 15/03/2024\nValor Total: R$ 1.500,00"

        result = self.adapter.parse("Nota Fiscal", text)

        assert result is not None
        assert isinstance(result, dict)
        assert "fornecedor" in result
        assert "cnpj" in result
        assert "data" in result
        assert "valor_total" in result

    def test_parse_method_with_invalid_classification(self):
        """Testa método parse com classificação inválida"""
        result = self.adapter.parse("Classificação Inválida", "algum texto")
        assert result is None

    def test_needs_fallback_with_good_data(self):
        """Testa needs_fallback com dados completos"""
        good_data = {
            "fornecedor": "Empresa XYZ",
            "cnpj": "12.345.678/0001-90",
            "data": "15/03/2024",
            "valor_total": "R$ 1.500,00"
        }

        assert not self.adapter.needs_fallback(good_data)

    def test_needs_fallback_with_missing_data(self):
        """Testa needs_fallback com dados faltando"""
        bad_data = {
            "fornecedor": None,
            "cnpj": None,
            "data": "15/03/2024",
            "valor_total": "R$ 1.500,00"
        }

        assert self.adapter.needs_fallback(bad_data)

    def test_needs_fallback_with_minimum_good_data(self):
        """Testa needs_fallback com dados mínimos aceitáveis"""
        # Apenas 1 campo None - deve passar
        data = {
            "fornecedor": "Empresa XYZ",
            "cnpj": None,
            "data": "15/03/2024",
            "valor_total": "R$ 1.500,00"
        }

        assert not self.adapter.needs_fallback(data)

    def test_parse_nota_fiscal_complete(self):
        """Testa parsing completo de nota fiscal"""
        text = """
        NOTA FISCAL
        Fornecedor: Tech Solutions Ltda
        CNPJ: 12.345.678/0001-90
        Data: 15/03/2024
        Valor Total: R$ 2.500,00
        """

        result = self.adapter.parse_nota_fiscal(text)

        assert result["fornecedor"] == "Fornecedor: Tech Solutions Ltda"
        assert result["cnpj"] == "12.345.678/0001-90"
        assert result["data"] == "15/03/2024"
        assert result["valor_total"] == "R$ 2.500,00"

    def test_parse_nota_fiscal_partial(self):
        """Testa parsing parcial de nota fiscal"""
        text = "Fornecedor: Empresa ABC"

        result = self.adapter.parse_nota_fiscal(text)

        assert result["fornecedor"] == "Fornecedor: Empresa ABC"
        assert result["cnpj"] is None
        assert result["data"] is None
        assert result["valor_total"] is None

    def test_parse_nota_fiscal_no_match(self):
        """Testa parsing de nota fiscal sem correspondências"""
        text = "Este texto não contém dados de nota fiscal"

        result = self.adapter.parse_nota_fiscal(text)

        assert all(value is None for value in result.values())

    def test_parse_contrato_complete(self):
        """Testa parsing completo de contrato"""
        text = """
        CONTRATO DE PRESTAÇÃO DE SERVIÇOS
        Contratante: Empresa A Ltda
        Contratado: Empresa B Ltda
        Valor: R$ 5.000,00
        Vigência: 01/01/2024
        """

        result = self.adapter.parse_contrato(text)

        assert result["contratante"] == "Contratante: Empresa A Ltda"
        assert result["contratado"] == "Contratado: Empresa B Ltda"
        assert result["valor"] == "R$ 5.000,00"
        assert result["vigencia"] == "01/01/2024"

    def test_parse_relatorio_complete(self):
        """Testa parsing completo de relatório de manutenção"""
        text = """
        RELATÓRIO DE MANUTENÇÃO
        Técnico: João Silva
        Data: 20/03/2024
        Problema: Equipamento com defeito
        Solução: Manutenção corretiva realizada
        """

        result = self.adapter.parse_relatorio(text)

        assert result["tecnico"] == "Técnico: João Silva"
        assert result["data"] == "20/03/2024"
        assert result["problema"] == "Problema: Equipamento com defeito"
        assert result["solucao"] == "Solução: Manutenção corretiva realizada"

    def test_extract_field_case_insensitive(self):
        """Testa que extract_field funciona com case insensitive"""
        text = "FORNECEDOR: EMPRESA XYZ"

        result = self.adapter.extract_field(text, r"Fornecedor[:\s]*(.*)")

        assert result == "FORNECEDOR: EMPRESA XYZ"

    def test_extract_field_no_match(self):
        """Testa extract_field quando não há correspondência"""
        text = "Texto sem o campo procurado"

        result = self.adapter.extract_field(text, r"Fornecedor[:\s]*(.*)")

        assert result is None

    def test_cnpj_pattern(self):
        """Testa padrão de CNPJ"""
        text = "CNPJ: 12.345.678/0001-90"

        result = self.adapter.parse_nota_fiscal(text)

        assert result["cnpj"] == "12.345.678/0001-90"

    def test_date_pattern(self):
        """Testa padrão de data"""
        text = "Data: 15/03/2024"

        result = self.adapter.parse_nota_fiscal(text)

        assert result["data"] == "15/03/2024"

    def test_currency_pattern(self):
        """Testa padrão de valor monetário"""
        text = "Valor Total: R$ 1.500,00"

        result = self.adapter.parse_nota_fiscal(text)

        assert result["valor_total"] == "R$ 1.500,00"