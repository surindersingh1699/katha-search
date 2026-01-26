# Step 8: React Frontend

## Overview

Web UI for searching katha and playing audio with React + Vite + TailwindCSS.

## Features

- Search by Gurbani tuk or semantic query
- Gurmukhi keyboard support (virtual keyboard)
- Results list with Gurbani + katha preview
- Audio player with timestamp seeking
- Responsive design

## Tech Stack

- **React 18** - UI framework
- **Vite** - Build tool
- **TailwindCSS** - Styling
- **Axios** - HTTP client

## Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── SearchBar.tsx
│   │   ├── ResultsList.tsx
│   │   ├── ResultCard.tsx
│   │   ├── AudioPlayer.tsx
│   │   └── GurmukhiKeyboard.tsx
│   ├── hooks/
│   │   └── useSearch.ts
│   ├── services/
│   │   └── api.ts
│   ├── App.tsx
│   └── main.tsx
├── index.html
├── tailwind.config.js
└── package.json
```

## Key Components

### SearchBar
- Text input with search button
- Toggle for Gurmukhi keyboard
- Search type selector (Gurbani / Semantic)

### ResultsList
- Displays search results
- Shows Gurbani in Gurmukhi script
- Katha preview text
- Click to play audio

### AudioPlayer
- Custom HTML5 audio player
- Seek to specific timestamp
- Shows current chunk info
- Play/pause, progress bar

## Setup

```bash
cd frontend
npm create vite@latest . -- --template react-ts
npm install
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm install axios
```

## Development

```bash
npm run dev
```

## Environment Variables

```env
# frontend/.env
VITE_API_URL=http://localhost:8000
```

## Build

```bash
npm run build
```

Output in `frontend/dist/` - ready for deployment.
