# RealTech2 - Market Heat Map Visualization

A React application for visualizing UK property market heat data on an interactive map. The app displays LSOA (Lower Layer Super Output Area) boundaries color-coded by market heat, helping users identify investment opportunities.

## Prerequisites

- Node.js 18+
- npm or yarn
- A Mapbox account and public access token
- LSOA boundary tileset uploaded to Mapbox Studio

## Quick Start

1. **Install dependencies**

   ```bash
   cd web
   npm install
   ```

2. **Configure environment variables**

   Copy the example environment file and fill in your values:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` with your configuration:

   ```env
   # API Configuration
   VITE_API_URL=http://localhost:8000/api

   # Mapbox Configuration
   # Get your token from https://account.mapbox.com/
   VITE_MAPBOX_TOKEN=pk.your_mapbox_public_token_here

   # LSOA Tileset Configuration
   # Upload LSOA boundaries to Mapbox Studio
   VITE_LSOA_TILESET_URL=mapbox://your-username.lsoa-boundaries
   ```

3. **Start the development server**

   ```bash
   npm run dev
   ```

   The app will be available at http://localhost:5173

## Available Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server with hot reload |
| `npm run build` | Build for production |
| `npm run preview` | Preview production build locally |
| `npm run lint` | Run ESLint |
| `npm test` | Run tests in watch mode |
| `npm run test:run` | Run tests once |

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `VITE_API_URL` | Yes | Backend API URL (default: http://localhost:8000/api) |
| `VITE_MAPBOX_TOKEN` | Yes | Mapbox public access token |
| `VITE_LSOA_TILESET_URL` | Yes | Mapbox tileset URL for LSOA boundaries |

## Setting Up Mapbox

1. Create a free account at [Mapbox](https://account.mapbox.com/)
2. Copy your **public** access token (starts with `pk.`)
3. Upload LSOA boundary data to Mapbox Studio:
   - Download from [ONS Geoportal](https://geoportal.statistics.gov.uk/)
   - Upload as a tileset in Mapbox Studio
   - Note the tileset URL (format: `mapbox://username.tileset-id`)

## Project Structure

```
web/
├── src/
│   ├── features/
│   │   └── map/                 # Map feature module
│   │       ├── MapContainer.tsx # Main map component
│   │       ├── LsoaLayer.tsx    # LSOA boundaries with heat coloring
│   │       ├── MapLegend.tsx    # Color legend component
│   │       ├── hooks/           # React Query hooks
│   │       └── types.ts         # Map-related types
│   ├── services/
│   │   └── api.ts              # API client
│   ├── types/
│   │   ├── geo.ts              # Geographic types
│   │   └── api.ts              # API response types
│   └── test/
│       └── setup.tsx           # Test configuration
├── .env.example                # Environment variable template
└── package.json
```

## Features

- **Interactive Map**: Pan, zoom, and navigate the London area
- **LSOA Boundaries**: View all Lower Layer Super Output Areas
- **Market Heat Coloring**: Color-coded areas based on price growth rate
  - Green: Opportunity (undervalued areas)
  - Yellow: Neutral
  - Red: Hot (overvalued areas)
- **Legend**: Clear color scale reference
- **Hover Highlighting**: Visual feedback on mouse interaction

## Tech Stack

- **React 19** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool
- **TailwindCSS 4** - Styling
- **React Map GL** - Mapbox wrapper for React
- **TanStack Query** - Server state management
- **Vitest** - Testing framework

## Testing

Run the test suite:

```bash
# Run all tests
npm run test:run

# Run tests in watch mode
npm test
```

## License

Proprietary - All rights reserved
