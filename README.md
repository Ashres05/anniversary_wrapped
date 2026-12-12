# Anniversary Wrapped
A monorepo with a **FastAPI** backend and **React + TypeScript** frontend built with **Vite**.
Uses **Firebase** for authentication, **Chakra UI** for components, and **MongoDB** as the database.

## Getting Started

### Dependencies
Install the following:
* [Node.js](https://nodejs.org) (includes `npm`)
* [uv](https://astral.sh) (add `uvicorn`)

### 1. Clone the repository
```shell
git clone https://github.com/Ashres05/anniversary_wrapped
cd anniversary_wrapped
```

### 2. Backend Setup
```shell
cd backend
uv sync
# TODO: Add .env setup for MongoDB & Firebase Admin credentials
# uv run fastapi dev
```

### 3. Frontend Setup
```shell
cd frontend
npm install
# TODO: Add .env setup for Firebase client config
# npm run dev
```
