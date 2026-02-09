import pypdf

pdf_path = "ISAPI_Face Recognition Terminals_Ultra Series.pdf"
output_file = "pdf_analysis.txt"

try:
    reader = pypdf.PdfReader(pdf_path)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(f"Total pages: {len(reader.pages)}\\n")
        
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if "UserRightPlanTemplate" in text:
                f.write(f"\\n--- Found in Page {i+1} ---\\n")
                lines = text.split('\\n')
                for j, line in enumerate(lines):
                    if "UserRightPlanTemplate" in line:
                        # Print context
                        start = max(0, j-20)
                        end = min(len(lines), j+40)
                        for k in range(start, end):
                            f.write(lines[k] + "\\n")
                        f.write("-" * 20 + "\\n")
                        
    print("Done analysis.")

except Exception as e:
    print(e)
