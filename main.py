from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from typing import Literal, TypedDict, Dict
from pdf2image import convert_from_path
import save_json as save
import json_adapter as adapter
import pytesseract
import asyncio
import os
import logging

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

# Lazy initialization of expensive objects
_model = None
_embeddings = None

def get_model():
    global _model
    if _model is None:
        _model = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            api_key=api_key
        )
    return _model

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings()
    return _embeddings

# Load all PDF files from the data/raw folder
def extract_text_ocr(pdf_path):
    images = convert_from_path(pdf_path)
    text = ""

    for img in images:
        text += pytesseract.image_to_string(img, lang="por")

    return text

def data_ingestion():
    data = [
        os.path.join("data/raw", f)
        for f in os.listdir("data/raw")
        if f.endswith(".pdf")
    ]

    documents = []

    for file in data:
        try:
            text = extract_text_ocr(file)

            if not text.strip():
                logging.warning("OCR falhou: %s", file)

            documents.append({
                "text": text,
                "source": file
            })

        except Exception as e:
            logging.error("Erro OCR %s: %s", file, e)

    return documents
    

class Route(TypedDict):
    classification: Literal[
        "Nota Fiscal", 
        "Contrato de Prestação de Serviços", 
        "Relatório de Manutenção", 
        "Não Classificado"]

nf_requirements = "Nota Fiscal: Contém dados como fornecedor, CNPJ, data, lista de itens (descrição, quantidade, valor) e valor total."
contrato_requirements = "Contrato de Prestação de Serviços: Contém partes (contratante/contratado), objeto do contrato, data de vigência e valor mensal."
relatorio_manutencao_requirements = "Relatório de Manutenção: Contém data, técnico responsável, equipamento, descrição do problema e solução aplicada."

requirements = {
    "Nota Fiscal": nf_requirements,
    "Contrato de Prestação de Serviços": contrato_requirements,
    "Relatório de Manutenção": relatorio_manutencao_requirements
}

classification_requirements_text = "\n\n".join(requirements.values())

prompt_extract_json = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            extraia os dados do arquivo em formato JSON. Estruture o JSON de acordo com a classificação do arquivo, 
            seguindo os seguintes requisitos:\n\n{requirements}.
            Cada tipo de dado listado nos requisitos da respectiva classificação deve ser uma chave 
            e o valor correspondente deve ser o conteúdo extraído do arquivo.
            Se um dado não for encontrado, a chave deve existir com valor null.
            Como chave única do Json, deve-se utilizar o nome do arquivo sem a extensão. Responda apenas com o JSON extraído.
            """
            
        ),
        (
            "human", "Extraia o seguinte arquivo:\n\n{file} classificado como {classification}"
        )
    ]
)

prompt_classify_files = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            Você é um classificador de documentos.

            Classifique o documento em UMA das categorias:

            - Nota Fiscal
            - Contrato de Prestação de Serviços
            - Relatório de Manutenção

            Regras:
            - Use apenas o conteúdo do documento
            - Seja preciso
            - Responda SOMENTE em JSON no formato:
              {{"classification": "<categoria>"}}

            Se não tiver certeza:
              {{"classification": "Não Classificado"}}

            Critérios:
            {requirements}
            """
            
        ),
        (
            "human", "Classifque o seguinte arquivo:\n\n{file}"
        )
    ]
)

class DocumentProcessor:
    def __init__(self, extract_chain):
        self.adapter = adapter.Adapter()
        self.parsers = self.adapter.parsers
        self.extract_chain = extract_chain

    async def process(self, text, classification, requirements, config):
        parser = self.adapter.parsers.get(classification)

        if not parser:
            return None

        parsed = parser(text)

        if self.adapter.needs_fallback(parsed):
            logging.info("Fallback LLM → %s", classification)
            parsed = await self.extract_chain.ainvoke({
                "file": text,
                "classification": classification,
                "requirements": requirements
            }, config)

        return parsed

router = prompt_classify_files | get_model().with_structured_output(Route)
extract_chain = prompt_extract_json | get_model() | JsonOutputParser()

class State(TypedDict):
    file: str
    classification: Route
    requirements: Dict[str, str]

async def router_node(estado: State, config=RunnableConfig): 
    return {"classification": await router.ainvoke(
        { "file": estado["file"], "requirements": classification_requirements_text }, config
        )}

async def extraction_node(estado: State, config=RunnableConfig):
    classification = estado["classification"]["classification"]

    if classification == "Não Classificado":
        logging.info("Não classificado: %s", estado['file'])
        return {}

    processor = DocumentProcessor(extract_chain)
    parsed = await processor.process(
        estado["file"],
        classification,
        requirements,
        config
    )

    save.save_classification_json(parsed, classification)

    return {"resposta": parsed}

def choose_node(estado: State) -> Literal["extract"]:
    return "extract"

grafo = StateGraph(State)

grafo.add_node("route", router_node)
grafo.add_node("extract", extraction_node)

grafo.add_edge(START, "route")
grafo.add_conditional_edges("route", choose_node)

grafo.add_edge("extract", END)

app = grafo.compile()

async def main():
    documents = data_ingestion()
    requirements = classification_requirements_text
    for doc in documents:
        await app.ainvoke(
            {"file": doc["text"], "requirements": requirements}
            )

if __name__ == "__main__":
    asyncio.run(main())