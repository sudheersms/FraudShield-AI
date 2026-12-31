FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 fraudshield && mkdir -p /app/data && chown -R fraudshield:fraudshield /app
COPY --chown=fraudshield:fraudshield . .
USER fraudshield
EXPOSE 8000
CMD ["uvicorn","fraudshield.api:app","--host","0.0.0.0","--port","8000"]
