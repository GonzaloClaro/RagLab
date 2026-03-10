#!/bin/bash
# RAG Learning Lab - Start Script
# Starts both backend (FastAPI) and frontend (Vite) servers

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}╔══════════════════════════════════════╗${NC}"
echo -e "${BLUE}║     RAG Learning Lab - v1.0          ║${NC}"
echo -e "${BLUE}║     Laboratorio Interactivo de RAG   ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════╝${NC}"
echo ""

# Copy .env if needed
if [ ! -f .env ]; then
  echo -e "${YELLOW}→ Creando .env desde .env.example...${NC}"
  cp .env.example .env
fi

# Create data directories
mkdir -p data/uploads data/indices

# Check Python venv
if [ ! -d .venv ]; then
  echo -e "${YELLOW}→ Creando entorno virtual Python...${NC}"
  python3 -m venv .venv
fi

echo -e "${GREEN}→ Activando entorno virtual...${NC}"
source .venv/bin/activate

# Install Python dependencies
echo -e "${GREEN}→ Instalando dependencias Python...${NC}"
pip install -q -r backend/requirements.txt

# Install frontend dependencies
if [ ! -d frontend/node_modules ]; then
  echo -e "${GREEN}→ Instalando dependencias frontend...${NC}"
  cd frontend && npm install && cd ..
fi

echo ""
echo -e "${GREEN}→ Iniciando backend (puerto 8000)...${NC}"
cd backend
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

echo -e "${GREEN}→ Iniciando frontend (puerto 5173)...${NC}"
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo -e "${BLUE}══════════════════════════════════════${NC}"
echo -e "${GREEN}✓ Backend:  http://localhost:8000${NC}"
echo -e "${GREEN}✓ Frontend: http://localhost:5173${NC}"
echo -e "${GREEN}✓ API Docs: http://localhost:8000/docs${NC}"
echo -e "${BLUE}══════════════════════════════════════${NC}"
echo ""
echo -e "${YELLOW}Presiona Ctrl+C para detener ambos servidores${NC}"

# Cleanup on exit
cleanup() {
  echo ""
  echo -e "${YELLOW}Deteniendo servidores...${NC}"
  kill $BACKEND_PID 2>/dev/null
  kill $FRONTEND_PID 2>/dev/null
  echo -e "${GREEN}✓ Servidores detenidos${NC}"
  exit 0
}

trap cleanup SIGINT SIGTERM

# Wait for both processes
wait
