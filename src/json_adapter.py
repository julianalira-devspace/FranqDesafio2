import re
from datetime import datetime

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
        if parsed is None:
            return True

        return any(
            v is None or (isinstance(v, str) and not v.strip())
            for v in parsed.values()
        )

    def extract_field(self, text, pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(0).strip() if match else None

    def validate_cnpj(self, cnpj):
        if not cnpj:
            return None

        digits = re.sub(r"\D", "", cnpj)
        if len(digits) != 14 or digits == digits[0] * 14:
            return None

        def calc_digit(numbers, multipliers):
            total = sum(int(n) * m for n, m in zip(numbers, multipliers))
            remainder = total % 11
            return "0" if remainder < 2 else str(11 - remainder)

        first_digit = calc_digit(digits[:12], [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
        second_digit = calc_digit(digits[:12] + first_digit, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])

        if digits[-2:] != first_digit + second_digit:
            return None

        return cnpj.strip()

    def validate_date(self, date_str):
        if not date_str:
            return None

        try:
            datetime.strptime(date_str.strip(), "%d/%m/%Y")
            return date_str.strip()
        except ValueError:
            return None

    def parse_currency(self, text):
        if not text:
            return None

        normalized = re.sub(r"[^0-9,.-]", "", text).replace(".", "").replace(",", ".").strip()
        if not normalized:
            return None

        try:
            return float(normalized)
        except ValueError:
            return None

    def parse_nota_fiscal(self, text):
        fornecedor = self.extract_field(text, r"Fornecedor[:\s]*(.*)")
        cnpj = self.validate_cnpj(self.extract_field(text, r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"))
        data = self.validate_date(self.extract_field(text, r"\d{2}/\d{2}/\d{4}"))
        valor_total = self.parse_currency(self.extract_field(text, r"R\$\s?[\d\.,]+"))

        return {
            "fornecedor": fornecedor,
            "cnpj": cnpj,
            "data": data,
            "valor_total": valor_total
        }

    def parse_contrato(self, text):
        contratante = self.extract_field(text, r"Contratante[:\s]*(.*)")
        contratado = self.extract_field(text, r"Contratado[:\s]*(.*)")
        valor = self.parse_currency(self.extract_field(text, r"R\$\s?[\d\.,]+"))
        vigencia = self.validate_date(self.extract_field(text, r"\d{2}/\d{2}/\d{4}"))

        return {
            "contratante": contratante,
            "contratado": contratado,
            "valor": valor,
            "vigencia": vigencia
        }

    def parse_relatorio(self, text):
        tecnico = self.extract_field(text, r"Técnico[:\s]*(.*)")
        data = self.validate_date(self.extract_field(text, r"\d{2}/\d{2}/\d{4}"))
        problema = self.extract_field(text, r"Problema[:\s]*(.*)")
        solucao = self.extract_field(text, r"Solução[:\s]*(.*)")

        return {
            "tecnico": tecnico,
            "data": data,
            "problema": problema,
            "solucao": solucao
        }