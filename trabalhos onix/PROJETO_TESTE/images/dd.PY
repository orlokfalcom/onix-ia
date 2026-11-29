from PIL import Image
import os

# --- CONFIGURAÇÕES ---
# Pasta onde o script está
PASTA_ORIGEM = os.path.dirname(os.path.abspath(__file__))
# Pasta de destino para imagens redimensionadas
PASTA_DESTINO = os.path.join(PASTA_ORIGEM, "imagens_redimensionadas")
LARGURA = 64
ALTURA = 64
FORMATO_SAIDA = "PNG"  # Pode ser 'PNG', 'JPEG', etc.

# Cria a pasta de destino se não existir
os.makedirs(PASTA_DESTINO, exist_ok=True)

# Lista todos os arquivos de imagem na pasta do script
arquivos = [f for f in os.listdir(PASTA_ORIGEM) if f.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".gif"))]

if not arquivos:
    print("Nenhuma imagem encontrada na pasta do script!")
else:
    print(f"{len(arquivos)} imagens encontradas. Iniciando redimensionamento...")

# Função para redimensionar e salvar a imagem
def redimensionar_imagem(caminho_entrada, caminho_saida):
    try:
        with Image.open(caminho_entrada) as img:
            # Converte para o modo correto
            if FORMATO_SAIDA.upper() == "PNG":
                img = img.convert("RGBA")
            else:
                img = img.convert("RGB")
            # Redimensiona
            img = img.resize((LARGURA, ALTURA), Image.LANCZOS)
            # Salva
            img.save(caminho_saida, FORMATO_SAIDA)
            print(f"[OK] {os.path.basename(caminho_saida)} salvo.")
    except Exception as e:
        print(f"[ERRO] Não foi possível processar {caminho_entrada}: {e}")

# Processa todas as imagens
for arquivo in arquivos:
    caminho_entrada = os.path.join(PASTA_ORIGEM, arquivo)
    nome_saida = os.path.splitext(arquivo)[0] + "." + FORMATO_SAIDA.lower()
    caminho_saida = os.path.join(PASTA_DESTINO, nome_saida)
    redimensionar_imagem(caminho_entrada, caminho_saida)

print("Processamento concluído!")
