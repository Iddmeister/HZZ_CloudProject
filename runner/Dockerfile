FROM python:latest

ADD runner.py ./
ADD hzz.py ./


COPY requirements.txt .

RUN pip install -r requirements.txt

CMD ["python", "-u", "./runner.py"]