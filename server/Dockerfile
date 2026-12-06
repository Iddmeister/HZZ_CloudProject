FROM python:latest

ADD server.html ./
ADD server.py ./

COPY requirements.txt .

RUN pip install -r requirements.txt

EXPOSE 5000

CMD ["python", "-u", "./server.py"]