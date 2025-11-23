'use client'

import { useState } from 'react'
import SqueezeTable from '@/components/SqueezeTable'
import TickerDetail from '@/components/TickerDetail'
import Filters from '@/components/Filters'
import TrainingPanel from '@/components/TrainingPanel'
import ForecastingPanel from '@/components/ForecastingPanel'

type TabType = 'scan' | 'train' | 'forecast'

export default function Home() {
  const [activeTab, setActiveTab] = useState<TabType>('scan')
  const [squeezeResults, setSqueezeResults] = useState([])
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const handleScan = async (tickers: string) => {
    setIsLoading(true)
    setSqueezeResults([])
    setSelectedTicker(null)

    try {
      const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'
      const response = await fetch(`${backendUrl}/squeeze/scan?tickers=${encodeURIComponent(tickers)}`)

      if (!response.ok) {
        throw new Error('Failed to scan tickers')
      }

      const data = await response.json()
      setSqueezeResults(data)
    } catch (error) {
      console.error('Error scanning tickers:', error)
      alert('Error scanning tickers. Make sure the backend is running.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleTickerClick = (ticker: string) => {
    setSelectedTicker(ticker)
  }

  const handleCloseDetail = () => {
    setSelectedTicker(null)
  }

  return (
    <main className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <div className="container mx-auto px-4 py-8">
        <header className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 dark:text-white mb-2">
            Short Squeeze Radar
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            ML-powered short squeeze prediction and forecasting dashboard
          </p>
          <div className="mt-4 p-4 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg">
            <p className="text-sm text-yellow-800 dark:text-yellow-200">
              <strong>Educational Use Only:</strong> This tool is for educational and research purposes only.
              Not financial advice. Always do your own research.
            </p>
          </div>
        </header>

        {/* Tab Navigation */}
        <div className="mb-6 border-b border-gray-200 dark:border-gray-700">
          <div className="flex space-x-8">
            <button
              onClick={() => setActiveTab('scan')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'scan'
                  ? 'border-blue-500 text-blue-600 dark:text-blue-400'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300 dark:text-gray-400 dark:hover:text-gray-300'
              }`}
            >
              🔍 Scan Tickers
            </button>
            <button
              onClick={() => setActiveTab('train')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'train'
                  ? 'border-blue-500 text-blue-600 dark:text-blue-400'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300 dark:text-gray-400 dark:hover:text-gray-300'
              }`}
            >
              🎯 Train Model
            </button>
            <button
              onClick={() => setActiveTab('forecast')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'forecast'
                  ? 'border-blue-500 text-blue-600 dark:text-blue-400'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300 dark:text-gray-400 dark:hover:text-gray-300'
              }`}
            >
              📈 Forecast
            </button>
          </div>
        </div>

        {/* Tab Content */}
        {activeTab === 'scan' && (
          <>
            <Filters onScan={handleScan} isLoading={isLoading} />

            {isLoading && (
              <div className="text-center py-12">
                <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
                <p className="mt-4 text-gray-600 dark:text-gray-400">Scanning tickers...</p>
              </div>
            )}

            {!isLoading && squeezeResults.length > 0 && (
              <SqueezeTable data={squeezeResults} onTickerClick={handleTickerClick} />
            )}

            {!isLoading && squeezeResults.length === 0 && !selectedTicker && (
              <div className="text-center py-12 text-gray-500 dark:text-gray-400">
                Enter ticker symbols above to scan for short squeeze probability
              </div>
            )}
          </>
        )}

        {activeTab === 'train' && (
          <TrainingPanel onTrainingComplete={() => {
            alert('Model training completed! The new model is now active.')
          }} />
        )}

        {activeTab === 'forecast' && (
          <ForecastingPanel />
        )}

        {selectedTicker && (
          <TickerDetail ticker={selectedTicker} onClose={handleCloseDetail} />
        )}
      </div>
    </main>
  )
}
