FROM python:3.11-slim

WORKDIR /app/spark

# 先安装并锁定依赖，构建后支持完全离线启动（避免答辩现场联网 pip install 失败或 sklearn 版本不兼容）
COPY spark/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY spark /app/spark

EXPOSE 5000

CMD ["uvicorn", "ml_service:app", "--host", "0.0.0.0", "--port", "5000"]
