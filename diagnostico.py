import pdfplumber

pdf_path = "PROYECTO SGO_PIU_Vers-01.pdf"

with pdfplumber.open(pdf_path) as pdf:
    for page_num, page in enumerate(pdf.pages, start=1):
        text = page.extract_text()
        if text:
            print(f"\n--- PÁGINA {page_num} ---\n")
            print(text[:500])  # primeras 500 caracteres de cada página
            print("...\n")