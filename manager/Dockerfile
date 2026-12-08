FROM python:3.11-slim

ADD manager.py ./
ADD hzz.py ./

COPY requirements.txt .

RUN pip install -r requirements.txt

CMD ["python", "-u", "./manager.py"]