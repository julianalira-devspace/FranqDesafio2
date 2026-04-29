# Testes do Projeto

Este projeto inclui uma suíte completa de testes unitários e de integração usando pytest.

## Estrutura dos Testes

```
tests/
├── unit/
│   ├── json_adapter_test.py   # Testes unitários para json_adapter.py
│   └── save_json_test.py      # Testes unitários para save_json.py
└── integration/
    └── main_tests.py          # Testes de integração para main.py
```

## Tipos de Testes

### Testes Unitários

- **json_adapter_test.py**: Testa a classe `Adapter` e seus parsers incluindo:
  - Parsing de Nota Fiscal, Contrato e Relatório
  - Validações de formato (CNPJ, data, valores monetários)
  - Lógica de fallback rigorosa (qualquer campo inválido força fallback)
  - Extração de campos com regex
  - Casos de erro e validações inválidas

- **save_json_test.py**: Testa a função `save_classification_json()` incluindo:
  - Salvamento de novos registros
  - Append a classificações existentes
  - Tratamento de tipos de dados (dict/string)
  - Criação automática de diretórios
  - Encoding UTF-8
  - Formatação JSON
  - Tratamento de erro para JSON inválido

### Testes de Integração

- **main_tests.py**: Testa o fluxo completo da aplicação incluindo:
  - Função `data_ingestion()` com OCR
  - Classe `DocumentProcessor` com fallback
  - Nós do grafo (router_node, extraction_node)
  - Pipeline completo com mocks
  - Tratamento de erros e métricas
  - Monitoramento de taxa de fallback
  - Alertas de qualidade de processamento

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
- Testar métricas de fallback

## Validações e Métricas Testadas

### Validações de Formato
- **CNPJ**: algoritmo brasileiro completo com dígitos verificadores
- **Datas**: formato dd/mm/yyyy com validação de datas reais
- **Valores**: conversão para float com tratamento de separadores brasileiros
- **Fallback**: acionamento automático quando validações falham

### Métricas de Monitoramento
- **Taxa de fallback**: cálculo e alertas quando > 20%
- **Contadores**: total processado e fallback usado
- **Logging**: warnings de degradação de qualidade

## Cobertura de Testes

Os testes cobrem:
- ✅ Funcionalidades principais (parsing, salvamento, pipeline)
- ✅ Validações de formato (CNPJ, datas, valores monetários)
- ✅ Casos de erro e validações inválidas
- ✅ Lógica de fallback rigorosa
- ✅ Métricas de monitoramento e alertas
- ✅ Edge cases e tratamento de dados inválidos
- ✅ Integração entre módulos
- ✅ Encoding, formatação e persistência
- ✅ Tratamento de JSON malformado