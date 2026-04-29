# FranqDesafio2

Projeto de extração e classificação de documentos PDF com OCR e IA.

## Visão geral

Este projeto lê PDFs em `data/raw/`, extrai o texto via OCR, classifica o documento em uma das categorias suportadas e salva o resultado em JSON organizado em `data/converted/`.

Categorias suportadas:
- Nota Fiscal
- Contrato de Prestação de Serviços
- Relatório de Manutenção

## Pré-requisitos

- Python 3.11+ recomendado
- `pip` instalado
- `Tesseract OCR` instalado no sistema
- `Poppler` instalado no sistema (necessário para `pdf2image`)
- chave de API da OpenAI configurada

### Instalação de dependências no macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Dependências do sistema

No macOS, instale:

```bash
brew install tesseract poppler
```

## Configuração

Crie um arquivo `.env` na raiz do projeto com a variável de ambiente:

```env
OPENAI_API_KEY=seu_token_aqui
```

## Estrutura de diretórios

- `data/raw/`: PDFs de entrada
- `data/converted/`: JSONs gerados por classificação
- `src/main.py`: pipeline principal de ingestão, classificação e extração
- `src/json_adapter.py`: adaptador com parsers locais e fallback para LLM
- `src/save_json.py`: lógica de persistência dos resultados
- `requirements.txt`: dependências do Python
- `tests/`: testes automatizados com pytest

## Execução

1. Coloque os arquivos PDF que serão processados em `data/raw/`.
2. Execute:

```bash
python main.py
```

3. Verifique os arquivos JSON gerados em `data/converted/`.

O sistema mostra logs detalhados do progresso, incluindo:
- Número total de documentos encontrados
- Progresso de processamento (documento X de Y)
- Status de cada documento (sucesso/erro/timeout)
- Métricas finais de processamento e taxa de fallback

## Como o sistema funciona

1. `main.py` lista todos os arquivos PDF em `data/raw/`.
2. Cada PDF é convertido em imagens com `pdf2image` e o texto é extraído com `pytesseract`.
3. O texto extraído é passado por um grafo de processamento (`langgraph`) composto por:
   - nó de roteamento: classifica o documento em uma das categorias suportadas
   - nó de extração: extrai campos relevantes usando parser local com validações rigorosas e, se necessário, fallback para a OpenAI
4. O resultado final é salvo em JSON no diretório `data/converted/`.

## Como funciona o fallback

O sistema implementa uma estratégia híbrida de extração com fallback inteligente:

1. **Parser local primário**: tenta extrair dados usando regex e validações específicas
2. **Validações de formato**: 
   - CNPJ brasileiro válido (algoritmo completo com dígitos verificadores)
   - Data no formato dd/mm/yyyy (validação de formato e datas reais)
   - Valores monetários convertidos para float (R$ 1.500,00 → 1500.0)
3. **Controle de erro**: qualquer campo vazio, None ou com formato inválido força o fallback
4. **Fallback LLM**: quando o parser local falha, aciona a OpenAI para extração completa
5. **Métricas de monitoramento**: rastreia taxa de fallback para detectar degradação de qualidade

## Métricas de monitoramento

O sistema monitora automaticamente a qualidade do processamento:

- **fallback**: contador de documentos que usaram LLM
- **total**: contador total de documentos processados  
- **fallback_rate**: taxa de fallback (fallback/total)

Quando `fallback_rate > 0.2` (20%), o sistema emite um warning de logging alertando sobre possível degradação da acurácia e necessidade de revisão do modelo.

## Testes

Execute os testes com:

```bash
pytest
```

## Justificativa da arquitetura escolhida

- **Separação de responsabilidades**: o projeto divide claramente ingestão, classificação, extração e persistência em módulos distintos. Isso facilita a manutenção, testes e expansão.
- **Tratamento de documentos anômalos**: há logging e fallback para casos em que o OCR falha, o texto fica vazio ou a classificação não é confiável. Documentos não classificados são descartados sem interromper o processo, mantendo o pipeline resiliente.
- **Parser local com fallback LLM**: o adaptador (`json_adapter.py`) tenta extrair informações com regex locais antes de acionar a IA. Essa abordagem reduz custo e latência, mantendo robustez quando o OCR ou o texto estiverem incompletos.
- **Validações de formato rigorosas**: CNPJ, datas e valores são validados antes de serem aceitos, garantindo qualidade dos dados extraídos e forçando fallback quando necessário.
- **Métricas de qualidade**: monitoramento automático da taxa de fallback permite detecção precoce de problemas de acurácia, com alertas quando a performance cai abaixo do limite aceitável.
- **Lazy initialization para performance**: o modelo e os embeddings são inicializados somente quando necessários, evitando cargas desnecessárias e acelerando a inicialização do pipeline. Isso economiza tempo e recursos, especialmente em execuções que processam poucos documentos ou apenas classificam textos.
- **Pipeline baseada em grafo**: o uso de `langgraph` garante um fluxo de processamento declarativo e modular. Isso permite adicionar novos nós ou rotas futuras sem reescrever a lógica central.
- **Testes unitários e de integração**: a suíte de testes cobre componentes isolados e fluxos mais amplos. Isso garante que parsers, persistência e o pipeline completo funcionem corretamente e ajuda a detectar regressões rapidamente.
- **Saída estruturada e previsível**: o prompt usa classes de saída JSON (`ChatPromptTemplate` + `JsonOutputParser`) para criar respostas consistentes e fáceis de armazenar.

## Observações

- O projeto assume que os PDFs contêm texto legível após o OCR. Documentos muito ruins ou imagens muito desfocadas podem gerar extrações incompletas.
- Para novos tipos de documento, basta adicionar um parser ao `Adapter` e incluir a nova categoria nas regras de classificação.
