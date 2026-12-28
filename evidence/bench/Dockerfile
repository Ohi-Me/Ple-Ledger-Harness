FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -qq poppler-utils procps file >/dev/null && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /r.txt
RUN pip install -q --no-cache-dir -r /r.txt numpy scipy pandas openpyxl matplotlib pymupdf pypdf pdfplumber python-docx
COPY . /bench
CMD ["python", "/bench/run_one.py"]
