from pathlib import Path

import fitz  # PyMuPDF


def extract_images_from_pdf(
    pdf_path: str | Path, output_dir: str | Path = "extracted_images"
) -> None:
    pdf_path = Path(pdf_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    saved = []

    for page_index in range(len(doc)):
        page = doc[page_index]
        images = page.get_images(full=True)

        for image_index, img in enumerate(images, start=1):
            xref = img[0]
            base_image = doc.extract_image(xref)

            image_bytes = base_image["image"]
            ext = base_image["ext"]

            output_path = output_dir / f"{page_index - 38}.{ext}"

            with open(output_path, "wb") as f:
                f.write(image_bytes)

            saved.append(output_path)

    doc.close()

    print(f"Extracted {len(saved)} images")
    for path in saved:
        print(path)


if __name__ == "__main__":
    extract_images_from_pdf(
        pdf_path="./data/raw/Card_ID List_JP.pdf", output_dir="./data/card_images"
    )
