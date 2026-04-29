import re

class Adapter:

    def __init__(self):
        self.parsers = {
            "Nota Fiscal": self.parse_nota_fiscal,
            "Contrato de Prestação de Serviços": self.parse_contrato,
            "Relatório de Manutenção": self.parse_relatorio
        }

    def parse(self, classification: str, text: str):
        parser = self.parsers.get(classification)

        if not parser:
            return None

        return parser(text)

    def needs_fallback(self, parsed: dict):
        return sum(v is None for v in parsed.values()) >= 2

    def extract_field(self, text, pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(0) if match else None

    def parse_nota_fiscal(self, text):
        return {
            "fornecedor": self.extract_field(text, r"Fornecedor[:\s]*(.*)"),
            "cnpj": self.extract_field(text, r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"),
            "data": self.extract_field(text, r"\d{2}/\d{2}/\d{4}"),
            "valor_total": self.extract_field(text, r"R\$\s?[\d\.,]+")
        }

    def parse_contrato(self, text):
        return {
            "contratante": self.extract_field(text, r"Contratante[:\s]*(.*)"),
            "contratado": self.extract_field(text, r"Contratado[:\s]*(.*)"),
            "valor": self.extract_field(text, r"R\$\s?[\d\.,]+"),
            "vigencia": self.extract_field(text, r"\d{2}/\d{2}/\d{4}")
        }

    def parse_relatorio(self, text):
        return {
            "tecnico": self.extract_field(text, r"Técnico[:\s]*(.*)"),
            "data": self.extract_field(text, r"\d{2}/\d{2}/\d{4}"),
            "problema": self.extract_field(text, r"Problema[:\s]*(.*)"),
            "solucao": self.extract_field(text, r"Solução[:\s]*(.*)")
        }