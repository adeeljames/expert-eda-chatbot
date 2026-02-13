from fpdf import FPDF
import io

class EDA_Report(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'EDA Auto-Generated Report', 0, 1, 'C')
        self.ln(10)

    def chapter_title(self, title):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, title, 0, 1, 'L')
        self.ln(4)

    def chapter_body(self, body):
        self.set_font('Arial', '', 10)
        self.multi_cell(0, 10, body)
        self.ln()

def generate_pdf_report(analysis_steps):
    pdf = EDA_Report()
    pdf.add_page()
    
    for step in analysis_steps:
        pdf.chapter_title("Analysis Step")
        pdf.chapter_body(step)
    
    return bytes(pdf.output())
