# Testes do Projeto

Este projeto inclui uma suíte completa de testes unitários e de integração usando pytest.

## Estrutura dos Testes

```
tests/
├── save_json_test.py      # Testes unitários para save_json.py
├── json_adapter_test.py   # Testes unitários para json_adapter.py
└── main_tests.py          # Testes de integração para main.py
```

## Tipos de Testes

### Testes Unitários

- **save_json_test.py**: Testa a função `save_classification_json()` incluindo:
  - Salvamento de novos registros
  - Append a classificações existentes
  - Tratamento de tipos de dados (dict/string)
  - Criação automática de diretórios
  - Encoding UTF-8
  - Formatação JSON

- **json_adapter_test.py**: Testa a classe `Adapter` e seus parsers incluindo:
  - Parsing de Nota Fiscal
  - Parsing de Contrato de Prestação de Serviços
  - Parsing de Relatório de Manutenção
  - Lógica de fallback
  - Extração de campos com regex

### Testes de Integração

- **main_tests.py**: Testa o fluxo completo da aplicação incluindo:
  - Função `data_ingestion()`
  - Classe `DocumentProcessor`
  - Nós do grafo (router_node, extraction_node)
  - Pipeline completo com mocks
  - Tratamento de erros
  - Função OCR

## Como Executar os Testes

### Pré-requisitos

```bash
pip install -r requirements.txt
```

### Executar Todos os Testes

```bash
pytest
```

### Executar Testes Específicos

```bash
# Apenas testes unitários
pytest tests/save_json_test.py tests/json_adapter_test.py

# Apenas testes de integração
pytest tests/main_tests.py

# Teste específico
pytest tests/save_json_test.py::TestSaveClassificationJson::test_save_new_classification_dict
```

### Executar com Cobertura

```bash
pytest --cov=. --cov-report=html
```

### Executar Testes Assíncronos

Os testes assíncronos são marcados com `@pytest.mark.asyncio` e são executados automaticamente.

## Configuração

O arquivo `pytest.ini` contém configurações específicas:
- Test paths: `tests/`
- Padrões de descoberta: `*_test.py`, `Test*`, `test_*`
- Opções: verbose, traceback curto, strict markers

## Mocks e Fixtures

Os testes utilizam extensivamente mocks para:
- Isolar unidades de teste
- Simular respostas de APIs (OpenAI)
- Mockar operações de I/O
- Simular OCR

## Cobertura de Testes

Os testes cobrem:
- ✅ Funcionalidades principais
- ✅ Casos de erro
- ✅ Edge cases
- ✅ Integração entre módulos
- ✅ Tratamento de dados inválidos
- ✅ Encoding e formatação