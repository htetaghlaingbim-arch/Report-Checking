import PyPDF2
import sys

def extract_pdf_text(pdf_path):
    try:
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ''
            # Extract first 5 pages
            for i, page in enumerate(reader.pages[:5]):
                text += f"\n--- Page {i+1} ---\n"
                text += page.extract_text()
                text += "\n"
            return text
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    pdf_path = r'C:\Users\Htet Aung Hlaing\Downloads\EIET Report Checking System\Monthly Report Format, Final Inspection Report Format & Checklist  Explanation.pdf'
    text = extract_pdf_text(pdf_path)
    print(text[:3000])  # Print first 3000 characters