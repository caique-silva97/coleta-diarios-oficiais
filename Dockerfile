FROM python:3.14-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por tzdata \
    && rm -rf /var/lib/apt/lists/*

ENV TZ=America/Sao_Paulo \
    PYTHONUNBUFFERED=1

# A API de Fortaleza só responde por IPv6 (o IPv4 aceita a conexão e fica calado).
# O IPv6 de uma rede Docker é privado (fd00::/8), e a tabela padrão do Linux
# prefere o IPv4 nesse caso. Esta tabela trata o IPv6 privado como o público.
RUN printf 'label ::1/128 0\nlabel ::/0 1\nlabel 2002::/16 2\nlabel ::/96 3\nlabel ::ffff:0:0/96 4\n' > /etc/gai.conf

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY coletar.py verificar.py ./
COPY dados/ dados/

ENTRYPOINT ["python"]
CMD ["verificar.py"]