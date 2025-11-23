'use client'

import { useState } from 'react'

interface FiltersProps {
  onScan: (tickers: string) => void
  isLoading: boolean
}

const PRESET_WATCHLISTS = {
  'Meme Stocks': 'GME,AMC,BB,NOK,BBBY',
  'High Short Interest': 'CLOV,WISH,SKLZ,RIDE',
  'Popular': 'TSLA,AAPL,NVDA,AMD,MSFT',
}

export default function Filters({ onScan, isLoading }: FiltersProps) {
  const [tickerInput, setTickerInput] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    if (!tickerInput.trim()) {
      alert('Please enter at least one ticker symbol')
      return
    }

    onScan(tickerInput)
  }

  const handlePresetClick = (preset: string) => {
    setTickerInput(PRESET_WATCHLISTS[preset as keyof typeof PRESET_WATCHLISTS])
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6 mb-6">
      <form onSubmit={handleSubmit}>
        <div className="mb-4">
          <label
            htmlFor="tickers"
            className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2"
          >
            Ticker Symbols
          </label>
          <input
            type="text"
            id="tickers"
            value={tickerInput}
            onChange={(e) => setTickerInput(e.target.value)}
            placeholder="Enter tickers separated by commas (e.g., GME,AMC,TSLA)"
            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent dark:bg-gray-700 dark:text-white"
            disabled={isLoading}
          />
        </div>

        <div className="flex flex-wrap gap-2 mb-4">
          <span className="text-sm text-gray-600 dark:text-gray-400 self-center">
            Quick select:
          </span>
          {Object.keys(PRESET_WATCHLISTS).map((preset) => (
            <button
              key={preset}
              type="button"
              onClick={() => handlePresetClick(preset)}
              disabled={isLoading}
              className="px-3 py-1 text-sm bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-md hover:bg-gray-300 dark:hover:bg-gray-600 disabled:opacity-50"
            >
              {preset}
            </button>
          ))}
        </div>

        <button
          type="submit"
          disabled={isLoading || !tickerInput.trim()}
          className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-2 px-4 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {isLoading ? 'Scanning...' : 'Scan for Squeeze Probability'}
        </button>
      </form>
    </div>
  )
}
