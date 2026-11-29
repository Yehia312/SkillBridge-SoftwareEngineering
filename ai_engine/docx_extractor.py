
from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table


def extract_container_text(container):
    extracted_content = []

    for block in container.iter_inner_content():
        if isinstance(block, Paragraph):
            text = block.text.strip()

            if text:
                extracted_content.append(text)

        elif isinstance(block, Table):
            for row in block.rows:
                for cell in row.cells:

                    cell_text = extract_container_text(cell)

                    if cell_text:
                        extracted_content.append(cell_text)

    return "\n".join(extracted_content)


def extract_docx_text(file_path: str | Path) -> str:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {path}"
        )

    if not path.is_file():
        raise ValueError("The provided path is not a file.")

    if path.suffix.lower() != ".docx":
        raise ValueError("Only DOCX files are supported.")

    try:
        document = Document(str(path))
        text = extract_container_text(document)

        return text

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            f"Could not read DOCX file: {path.name}"
        ) from error
