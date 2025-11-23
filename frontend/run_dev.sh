#!/bin/bash

# Short Squeeze Radar - Frontend Development Server

echo "Starting Short Squeeze Radar Frontend..."

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

# Copy .env.local if it doesn't exist
if [ ! -f ".env.local" ]; then
    echo "Creating .env.local file..."
    cp ../.env.example .env.local
fi

# Run development server
echo "Starting Next.js server on http://localhost:3000"
npm run dev
