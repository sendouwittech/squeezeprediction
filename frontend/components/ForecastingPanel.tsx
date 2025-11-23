'use client'

import { useState } from 'react'
import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from 'chart.js'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

interface ForecastData {
  ticker: string
  current_probability: number
  forecast: Array<{
    day: number
    date: string
    probability: number
    lower_bound: number
    upper_bound: number
    std_dev: number
  }>
  risk_factors: Array<{
    factor: string
    severity: string
    value: string
    description: string
  }>
  recommendation: {
    action: string
    color: string
    description: string
    trend: string
    confidence: string
    key_risks: number
  }
}

export default function ForecastingPanel() {
  const [ticker, setTicker] = useState('')
  const [daysAhead, setDaysAhead] = useState(5)
  const [isLoading, setIsLoading] = useState(false)
  const [forecast, setForecast] = useState<ForecastData | null>(null)

  const handleForecast = async () => {
    if (!ticker.trim()) {
      alert('Please enter a ticker symbol')
      return
    }

    setIsLoading(true)
    setForecast(null)

    try {
      const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'
      const response = await fetch(
        `${backendUrl}/training/predict/forecast?ticker=${ticker.toUpperCase()}&days_ahead=${daysAhead}`
      )

      if (!response.ok) {
        throw new Error('Failed to generate forecast')
      }

      const data = await response.json()
      setForecast(data)
    } catch (error) {
      console.error('Forecast error:', error)
      alert('Failed to generate forecast. Make sure the backend is running.')
    } finally {
      setIsLoading(false)
    }
  }

  const getChartData = () => {
    if (!forecast) return null

    return {
      labels: forecast.forecast.map(f => f.date),
      datasets: [
        {
          label: 'Squeeze Probability',
          data: forecast.forecast.map(f => f.probability * 100),
          borderColor: 'rgb(59, 130, 246)',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          fill: true,
        },
        {
          label: 'Upper Bound (90%)',
          data: forecast.forecast.map(f => f.upper_bound * 100),
          borderColor: 'rgba(239, 68, 68, 0.5)',
          backgroundColor: 'rgba(239, 68, 68, 0.05)',
          borderDash: [5, 5],
          fill: false,
        },
        {
          label: 'Lower Bound (10%)',
          data: forecast.forecast.map(f => f.lower_bound * 100),
          borderColor: 'rgba(16, 185, 129, 0.5)',
          backgroundColor: 'rgba(16, 185, 129, 0.05)',
          borderDash: [5, 5],
          fill: false,
        },
      ],
    }
  }

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top' as const,
      },
      title: {
        display: true,
        text: 'Squeeze Probability Forecast',
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        max: 100,
        title: {
          display: true,
          text: 'Probability (%)',
        },
      },
    },
  }

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'high': return 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300'
      case 'medium': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300'
      default: return 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300'
    }
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
            Squeeze Forecasting
          </h2>
          <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
            Generate probability forecast with confidence intervals
          </p>
        </div>
        <div className="text-right">
          <div className="text-3xl">📈</div>
        </div>
      </div>

      {/* Input Form */}
      <div className="space-y-4 mb-6">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Ticker Symbol
            </label>
            <input
              type="text"
              value={ticker}
              onChange={(e) => setTicker(e.target.value.toUpperCase())}
              placeholder="e.g., GME"
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
              disabled={isLoading}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Days Ahead
            </label>
            <select
              value={daysAhead}
              onChange={(e) => setDaysAhead(Number(e.target.value))}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg dark:bg-gray-700 dark:text-white"
              disabled={isLoading}
            >
              <option value={3}>3 days</option>
              <option value={5}>5 days</option>
              <option value={7}>7 days</option>
              <option value={14}>14 days</option>
            </select>
          </div>
        </div>

        <button
          onClick={handleForecast}
          disabled={isLoading || !ticker.trim()}
          className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium py-2 px-4 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {isLoading ? 'Generating Forecast...' : 'Generate Forecast'}
        </button>
      </div>

      {/* Loading State */}
      {isLoading && (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Running Monte Carlo simulation...</p>
        </div>
      )}

      {/* Forecast Results */}
      {!isLoading && forecast && (
        <div className="space-y-6">
          {/* Recommendation */}
          <div className={`bg-${forecast.recommendation.color}-50 dark:bg-${forecast.recommendation.color}-900/20 border border-${forecast.recommendation.color}-200 dark:border-${forecast.recommendation.color}-800 rounded-lg p-4`}>
            <div className="flex items-start justify-between">
              <div>
                <h3 className={`text-lg font-bold text-${forecast.recommendation.color}-900 dark:text-${forecast.recommendation.color}-200`}>
                  {forecast.recommendation.action}
                </h3>
                <p className={`text-sm text-${forecast.recommendation.color}-800 dark:text-${forecast.recommendation.color}-300 mt-1`}>
                  {forecast.recommendation.description}
                </p>
                <div className="flex gap-4 mt-2 text-xs">
                  <span className={`text-${forecast.recommendation.color}-700 dark:text-${forecast.recommendation.color}-400`}>
                    Trend: {forecast.recommendation.trend}
                  </span>
                  <span className={`text-${forecast.recommendation.color}-700 dark:text-${forecast.recommendation.color}-400`}>
                    Confidence: {forecast.recommendation.confidence}
                  </span>
                </div>
              </div>
              <div className={`text-3xl font-bold text-${forecast.recommendation.color}-600`}>
                {forecast.current_probability.toFixed(1)}%
              </div>
            </div>
          </div>

          {/* Chart */}
          <div className="bg-gray-50 dark:bg-gray-900 p-4 rounded-lg">
            <Line data={getChartData()!} options={chartOptions} />
          </div>

          {/* Risk Factors */}
          {forecast.risk_factors.length > 0 && (
            <div>
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">
                Risk Factors
              </h3>
              <div className="space-y-2">
                {forecast.risk_factors.map((risk, idx) => (
                  <div
                    key={idx}
                    className="bg-gray-50 dark:bg-gray-900 p-3 rounded-lg flex items-start justify-between"
                  >
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="font-medium text-gray-900 dark:text-white">
                          {risk.factor}
                        </span>
                        <span className={`px-2 py-0.5 text-xs rounded-full ${getSeverityColor(risk.severity)}`}>
                          {risk.severity}
                        </span>
                      </div>
                      <p className="text-sm text-gray-600 dark:text-gray-400">
                        {risk.description}
                      </p>
                    </div>
                    <div className="text-right ml-4">
                      <span className="font-bold text-gray-900 dark:text-white">
                        {risk.value}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
