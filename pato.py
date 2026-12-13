from io import BytesIO
from pathlib import Path

from PIL import Image
from rembg import new_session, remove

INPUT_DIR = Path("imagenes_entrada")
OUTPUT_DIR = Path("imagenes_salida")
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def main():
    if not INPUT_DIR.is_dir():
        raise FileNotFoundError(f"No existe la carpeta de entrada: {INPUT_DIR}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    image_paths = sorted(
        path
        for path in INPUT_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not image_paths:
        print(f"No se encontraron imágenes compatibles en {INPUT_DIR}.")
        return

    session = new_session("isnet-general-use")
    used_output_paths = set()
    failures = 0

    for index, input_path in enumerate(image_paths, start=1):
        output_path = OUTPUT_DIR / f"{input_path.stem}.jpg"
        suffix = 2
        while output_path in used_output_paths:
            output_path = OUTPUT_DIR / f"{input_path.stem}_{suffix}.jpg"
            suffix += 1
        used_output_paths.add(output_path)

        print(f"[{index}/{len(image_paths)}] Procesando {input_path.name}...")
        try:
            with Image.open(input_path) as source:
                original_size = source.size

            cutout_bytes = remove(input_path.read_bytes(), session=session)
            with Image.open(BytesIO(cutout_bytes)) as cutout:
                subject = cutout.convert("RGBA")

            if subject.size != original_size:
                raise ValueError(
                    f"El tamaño del recorte {subject.size} no coincide con el original {original_size}"
                )

            white_background = Image.new("RGB", original_size, (255, 255, 255))
            white_background.paste(subject, mask=subject.getchannel("A"))
            white_background.save(output_path, format="JPEG", quality=95)
            print(f"[{index}/{len(image_paths)}] Guardada: {output_path}")
        except Exception as error:
            failures += 1
            print(f"[{index}/{len(image_paths)}] ERROR en {input_path.name}: {error}")

    print(f"Proceso terminado: {len(image_paths) - failures}/{len(image_paths)} imágenes correctas.")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
