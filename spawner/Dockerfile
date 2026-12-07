FROM python:3.11-slim

ADD spawner.py ./
ADD hzz.py ./

COPY requirements.txt .

RUN pip install -r requirements.txt

CMD ["python", "-u", "./spawner.py"]