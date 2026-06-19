FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .

RUN apt-get update && apt-get install -y build-essential cmake gcc g++ && rm -rf /var/lib/apt/lists/*

RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

WORKDIR /app/src

CMD ["uvicorn" , "main:app" , "--host", "0.0.0.0","--port" , "8000" , "--reload"]