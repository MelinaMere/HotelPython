FROM python:3.12-slim

#establece directorio
WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt
#copia resto de codigo
COPY . .

EXPOSE 5000

#CMD ["python3", "app.py"]
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]