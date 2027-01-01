FROM python:3.12-slim
RUN pip install --no-cache-dir 'numpy>=1.26,<3'
WORKDIR /runner
COPY runner.py /runner/runner.py
USER 65534:65534
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
ENTRYPOINT ["python", "-I", "/runner/runner.py"]
