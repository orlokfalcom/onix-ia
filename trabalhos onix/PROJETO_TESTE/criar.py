import os
from PIL import Image, ImageDraw
from pathlib import Path

# Supondo que 'criar' seja um arquivo Python separado
# que contém as definições para draw_character, SIZE, DIRECTIONS, FRAME_COUNT
# Você precisará ter essas variáveis e a função 'draw_character'
# importadas ou definidas no seu ambiente.
# Exemplo de como elas poderiam ser definidas:
# SIZE = (64, 64) # Largura, Altura do sprite
# DIRECTIONS = ['up', 'down', 'left', 'right'] # Direções do movimento
# FRAME_COUNT = 4 # Número de quadros por animação
# def draw_character(draw_context, frame_index, direction_name, char_color):
#    # Esta é uma função de exemplo para desenhar um quadrado ou círculo.
#    # SUBSTITUA PELA SUA LÓGICA DE DESENHO REAL DO PERSONAGEM.
#    if direction_name == 'up':
#        draw_context.rectangle([(10, 10), (50, 50)], fill=char_color)
#    else:
#        draw_context.ellipse([(10, 10), (50, 50)], fill=char_color)


def create_sprites(prefix, color):
    """
    Cria uma série de imagens de sprite para um personagem,
    salvando-as em uma subpasta dentro da pasta 'Documentos' do usuário.

    Args:
        prefix (str): Prefixo para os nomes dos arquivos dos sprites (ex: 'player').
        color (tuple): Cor do personagem no formato RGBA (ex: (255, 0, 0, 255) para vermelho).
    """
    # 1. Define o diretório base para salvar as imagens de forma robusta
    #    Path.home() obtém o diretório 'home' do usuário (ex: C:\Users\seu_usuario)
    #    '/Documentos/' é usado para sistemas operacionais Windows em Português.
    #    '/sprites_gerados' é uma pasta personalizada para organizar os sprites.
    output_base_dir = Path.home() / 'Documentos' / 'sprites_gerados'

    # 2. Adiciona o prefixo do personagem como uma subpasta para melhor organização
    #    Ex: C:\Users\seu_usuario\Documentos\sprites_gerados\personagem_vermelho
    images_dir = output_base_dir / prefix

    print(f"Diretório de trabalho atual (cwd): {os.getcwd()}")
    print(f"Diretório de saída planejado para sprites: {images_dir}")

    try:
        # Tenta criar o diretório e todas as suas pastas pai, se não existirem.
        # 'parents=True' garante que Path.home() / 'Documentos' / 'sprites_gerados'
        # seja criado se ainda não existir.
        # 'exist_ok=True' evita um erro caso a pasta já exista.
        images_dir.mkdir(parents=True, exist_ok=True)

        # Verifica se o diretório foi criado ou já existia e é acessível
        if images_dir.is_dir():
            print(f"Diretório '{images_dir}' pronto para uso.")
        else:
            print(f"Erro: O diretório '{images_dir}' não foi encontrado/criado após a tentativa.")
            return # Sai da função se o diretório não estiver pronto
    except Exception as e:
        print(f"ERRO CRÍTICO: Falha ao criar o diretório '{images_dir}': {e}")
        print("Por favor, verifique as permissões de escrita para a sua pasta 'Documentos' ou o caminho.")
        return # Sai da função em caso de falha na criação do diretório

    # --- Teste de salvamento de arquivo simples antes do loop principal ---
    # Este teste é crucial para verificar se o problema de permissão/caminho foi resolvido.
    # Se este teste falhar, o loop principal também falhará.
    test_file_path = images_dir / 'test_salvamento.png'
    try:
        # Cria uma imagem de teste (vermelha, 64x64 pixels)
        img_test = Image.new('RGBA', SIZE, (255, 0, 0, 255))
        img_test.save(test_file_path)
        print(f"Imagem de teste salva com sucesso: {test_file_path}")
    except Exception as e:
        print(f"FALHA CRÍTICA: Não foi possível salvar a imagem de teste '{test_file_path}': {e}")
        print("Isso indica um problema persistente de permissão ou que o caminho ainda está incorreto.")
        return # Sai da função se o teste falhar, pois o resto do código não funcionaria

    # --- Loop principal para criar e salvar os sprites ---
    # Percorre cada direção e cada quadro para gerar os sprites
    for direction in DIRECTIONS:
        for frame in range(1, FRAME_COUNT + 1):
            # Cria uma nova imagem transparente para cada sprite
            img = Image.new('RGBA', SIZE, (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)

            # Chama a sua função externa para desenhar o personagem
            # Certifique-se de que draw_character está definida no seu módulo 'criar.py'
            draw_character(draw, frame - 1, direction, color)

            # Constrói o nome do arquivo final do sprite
            # Ex: personagem_vermelho_up_1.png
            filename = images_dir / f'{prefix}_{direction}_{frame}.png'

            print(f"Tentando salvar imagem: {filename}")

            try:
                img.save(filename)
                print(f"Salvo: {filename}")
            except Exception as e:
                print(f"Erro ao salvar '{filename}': {e}")
                print("Verifique se o nome do arquivo é válido e se ainda há espaço em disco.")

# --- Bloco de teste: Executa a função create_sprites quando o script é rodado diretamente ---
if __name__ == "__main__":
    # IMPORTANTE: Você deve ter o seu arquivo 'criar.py' no mesmo diretório
    # e ter as variáveis SIZE, DIRECTIONS, FRAME_COUNT e a função draw_character
    # definidas nele.
    # Para que este exemplo seja executável sem o seu 'criar.py',
    # estou incluindo definições de exemplo. REMOVA ESTAS DEFINIÇÕES
    # SE VOCÊ JÁ TEM SEU 'criar.py' IMPORTADO.

    # Exemplo de Definições para Teste (Remova se já tem 'criar.py')
    SIZE = (64, 64) # Tamanho padrão para sprites
    DIRECTIONS = ['up', 'down'] # Reduzido para testar mais rápido
    FRAME_COUNT = 2 # Reduzido para testar mais rápido

    # Função de Desenho de Exemplo (Remova se já tem 'criar.py')
    def draw_character(draw_context, frame_index, direction_name, char_color):
        """
        Função de desenho de exemplo para criar um quadrado ou círculo.
        Substitua esta função pela sua lógica real de desenho de personagem.
        """
        if direction_name == 'up':
            # Desenha um quadrado que se move um pouco para a direita
            draw_context.rectangle([(10 + frame_index * 5, 10), (50 + frame_index * 5, 50)], fill=char_color)
        else:
            # Desenha uma elipse que se move um pouco para baixo
            draw_context.ellipse([(10, 10 + frame_index * 5), (50, 50 + frame_index * 5)], fill=char_color)
    # --- FIM das Definições para Teste ---

    print("--- Iniciando a Geração de Sprites ---")

    # Exemplo de chamada da função para gerar sprites de um personagem vermelho
    print("\n--- Gerando sprites para 'personagem_vermelho' (cor vermelha) ---")
    create_sprites('personagem_vermelho', (255, 0, 0, 255)) # Cor vermelha (RGBA)

    # Exemplo de chamada da função para gerar sprites de um personagem azul
    print("\n--- Gerando sprites para 'personagem_azul' (cor azul) ---")
    create_sprites('personagem_azul', (0, 0, 255, 255))   # Cor azul (RGBA)

    print("\n--- Geração de Sprites Finalizada ---")
