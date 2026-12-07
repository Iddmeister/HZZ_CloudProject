FROM python:3.11-slim

ADD server.html ./
ADD plotter.py ./
ADD server.py ./

COPY requirements.txt .

RUN pip install -r requirements.txt

EXPOSE 5000

CMD ["python", "-u", "./server.py"]