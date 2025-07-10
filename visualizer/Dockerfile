FROM python:3.12-slim
WORKDIR /app
COPY ../requirements.txt ./requirements.txt 
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV API_URL=http://localhost:8000
ENV PYTHONPATH="${PYTHONPATH}:/app"
CMD ["python", "visualizer/gradio_app.py"]
