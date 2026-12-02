from pathlib import Path
import pymupdf


def extract_text(file_path: str | Path) -> str:
    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF file not found: {pdf_path}"
        )

    if not pdf_path.is_file():
        raise ValueError("The provided path is not a file.")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    try:
        with pymupdf.open(pdf_path) as document:
            if len(document) == 0:
                raise ValueError("The PDF contains no pages.")

            extracted_pages = []

            for page in document:
                page_text = page.get_text("text",sort=True)
                extracted_pages.append(page_text)

        full_text = "\n".join(extracted_pages)

        return full_text

    except pymupdf.FileDataError as error:
        raise ValueError(
            "Could not read the PDF. "
            "The file may be corrupted or invalid."
        ) from error