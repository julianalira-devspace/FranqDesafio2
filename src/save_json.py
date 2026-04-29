import json
import os

def save_classification_json(json_data: dict | str, classification: str) -> dict:
    """
    Salva ou appendar um registro JSON em um arquivo específico da classificação.
    
    Args:
        json_data: Dicionário ou string JSON contendo os dados a serem salvos
        classification: Nome da classificação (ex: "Nota Fiscal", "Contrato de Prestação de Serviços", etc)
    
    Returns:
        O mesmo json_data passado como entrada (para compatibilidade com chains)
    """
    # Criar diretório de saída se não existir
    output_dir = "data/converted"
    os.makedirs(output_dir, exist_ok=True)
    
    # Converter string para dict se necessário
    if isinstance(json_data, str):
        data_dict = json.loads(json_data)
    else:
        data_dict = json_data
    
    # Definir nome do arquivo baseado na classificação
    file_name = f"{classification.lower().replace(' ', '_').replace('/', '_')}.json"
    file_path = os.path.join(output_dir, file_name)
    
    # Carregar dados existentes ou criar nova estrutura
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = json.load(f)
    else:
        content = {classification: []}
    
    # Appendar novo registro
    if classification not in content:
        content[classification] = []
    
    content[classification].append(data_dict)
    
    # Salvar arquivo atualizado
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(content, f, ensure_ascii=False, indent=2)
    
    print(f"✓ Registro salvo em: {file_path}")
    
    return json_data


