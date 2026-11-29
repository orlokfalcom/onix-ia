from pathlib import Path
from PIL import Image, ImageDraw
from criar import draw_character, SIZE, DIRECTIONS, FRAME_COUNT

def create_sprites(prefix, color):
    try:
        # Define o diretório base em Documentos/teste/images (pode ajustar se quiser)
        images_dir = Path.home() / 'Documentos' / 'teste' / 'images'
        images_dir.mkdir(parents=True, exist_ok=True)

        print(f"Diretório de imagens: {images_dir.resolve()}")

        # Teste salvar arquivo simples antes do loop
        test_file = images_dir / 'test.png'
        img_test = Image.new('RGBA', SIZE, (255, 0, 0, 255))
        img_test.save(test_file)
        print(f"Imagem de teste salva com sucesso: {test_file.resolve()}")

        for direction in DIRECTIONS:
            for frame in range(1, FRAME_COUNT + 1):
                img = Image.new('RGBA', SIZE, (0, 0, 0, 0))
                draw = ImageDraw.Draw(img)
                draw_character(draw, frame - 1, direction, color)

                filename = images_dir / f'{prefix}_{direction}_{frame}.png'
                print(f"Salvando imagem: {filename.resolve()}")

                img.save(filename)
                print(f"Imagem salva: {filename.name}")

    except FileNotFoundError:
        print("Erro: Caminho base não encontrado. Verifique o sistema.")
    except PermissionError:
        print(f"Erro: Permissão negada para gravar no diretório {images_dir}.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
