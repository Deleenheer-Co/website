FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir 'waitress>=3.0.2,<4' 'whitenoise>=6.9,<7'
COPY server/webwin.py server/production.py ./server/
COPY dist ./dist/
WORKDIR /app/server
USER nobody
CMD ["sh", "-c", "exec waitress-serve --listen=0.0.0.0:${PORT:-8080} production:application"]
