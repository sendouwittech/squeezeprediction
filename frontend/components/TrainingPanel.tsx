'use client'

import { useState } from 'react'
import TrainingProgress from './TrainingProgress'
import ModelManager from './ModelManager'

interface TrainingPanelProps {
  onTrainingComplete?: () => void
}

// Known historical squeeze stocks
const KNOWN_SQUEEZE_TICKERS = [
  'GME', 'AMC', 'SPCE', 'CLOV', 'BBBY', 'WISH', 'SKLZ', 'RIDE',
  'BB', 'NOK', 'KOSS', 'EXPR', 'NAKD', 'SNDL', 'TLRY', 'WKHS'
]

export default function TrainingPanel({ onTrainingComplete }: TrainingPanelProps) {
  const [referenceTickers, setReferenceTickers] = useState<string[]>(KNOWN_SQUEEZE_TICKERS.slice(0, 8))
  const [targetTicker, setTargetTicker] = useState('')
  const [startDate, setStartDate] = useState('2020-01-01')
  const [endDate, setEndDate] = useState('2023-12-31')
  const [modelName, setModelName] = useState('')
  const [isTraining, setIsTraining] = useState(false)
  const [jobId, setJobId] = useState<string | null>(null)

  const handleAddTicker = (ticker: string) => {
    const normalized = ticker.toUpperCase().trim()
    if (normalized && !referenceTickers.includes(normalized)) {
      setReferenceTickers([...referenceTickers, normalized])
    }
  }

  const handleRemoveTicker = (ticker: string) => {
    setReferenceTickers(referenceTickers.filter(t => t !== ticker))
  }

  const handleStartTraining = async () => {
    if (referenceTickers.length === 0) {
      alert('Please add at least one reference ticker')
      return
    }

    setIsTraining(true)

    try {
      const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'
      const response = await fetch(`${backendUrl}/training/train`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          reference_tickers: referenceTickers,
          target_ticker: targetTicker || null,
          start_date: startDate,
          end_date: endDate,
          model_name: modelName || null,
        }),
      })

      if (!response.ok) {
        throw new Error('Failed to start training')
      }

      const data = await response.json()
      setJobId(data.job_id)

    } catch (error) {
      console.error('Training error:', error)
      alert('Failed to start training. Make sure the backend is running.')
      setIsTraining(false)
    }
  }

  const handleTrainingComplete = () => {
    setIsTraining(false)
    setJobId(null)
    onTrainingComplete?.()
  }

  return (
    <div className="space-y-6">
      {/* Model Manager */}
      <ModelManager />

      {/* Training Panel */}
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
              Train Custom Model
            </h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
              Train a model on historical short squeeze events to improve predictions
            </p>
          </div>
          <div className="text-right">
            <div className="text-3xl">🎯</div>
          </div>
        </div>

      {!isTraining ? (
        <div className="space-y-6">
          {/* Reference Tickers */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Reference Tickers (Historical Squeezes)
            </label>
            <div className="flex flex-wrap gap-2 mb-2">
              {referenceTickers.map((ticker) => (
                <span
                  key={ticker}
                  className="inline-flex items-center px-3 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300 rounded-full text-sm"
                >
                  {ticker}
                  <button
                    onClick={() => handleRemoveTicker(ticker)}
                    className="ml-2 text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-200"
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
            <input
              type="text"
              placeholder="Add ticker (e.g., GME) and press Enter"
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  handleAddTicker(e.currentTarget.value)
                  e.currentTarget.value = ''
                }
              }}
            />
            <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
              Add tickers of stocks that experienced short squeezes in the past
            </p>
          </div>

          {/* Target Ticker (Optional) */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Target Ticker to Analyze (Optional)
            </label>
            <input
              type="text"
              value={targetTicker}
              onChange={(e) => setTargetTicker(e.target.value.toUpperCase())}
              placeholder="e.g., TSLA (leave empty for general model)"
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
            />
          </div>

          {/* Date Range */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Start Date
              </label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                End Date
              </label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
              />
            </div>
          </div>

          {/* Model Name */}
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Model Name (Optional)
            </label>
            <input
              type="text"
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              placeholder="Auto-generated if empty"
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
            />
          </div>

          {/* Training Info */}
          <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
            <h4 className="font-semibold text-blue-900 dark:text-blue-200 mb-2">
              How Training Works:
            </h4>
            <ul className="text-sm text-blue-800 dark:text-blue-300 space-y-1">
              <li>• Fetches historical data for reference tickers</li>
              <li>• Labels squeeze events based on 50% price increase threshold</li>
              <li>• Trains XGBoost model with time-series validation</li>
              <li>• Typically takes 2-5 minutes depending on ticker count</li>
            </ul>
          </div>

          {/* Start Training Button */}
          <button
            onClick={handleStartTraining}
            disabled={referenceTickers.length === 0}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 px-4 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Start Training ({referenceTickers.length} reference tickers)
          </button>
        </div>
      ) : (
        <TrainingProgress jobId={jobId!} onComplete={handleTrainingComplete} />
      )}
      </div>
    </div>
  )
}
