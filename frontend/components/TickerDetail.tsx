'use client'

import { useEffect, useState } from 'react'
import { getTickerDetail, type TickerDetail as TickerDetailType } from '@/lib/api'

interface TickerDetailProps {
  ticker: string
  onClose: () => void
}

export default function TickerDetail({ ticker, onClose }: TickerDetailProps) {
  const [data, setData] = useState<TickerDetailType | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchDetail = async () => {
      setIsLoading(true)
      setError(null)

      try {
        const detail = await getTickerDetail(ticker)
        setData(detail)
      } catch (err) {
        setError('Failed to load ticker details')
        console.error(err)
      } finally {
        setIsLoading(false)
      }
    }

    fetchDetail()
  }, [ticker])

  if (isLoading) {
    return (
      <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
        <div className="bg-white dark:bg-gray-800 rounded-lg p-8">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading {ticker}...</p>
        </div>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
        <div className="bg-white dark:bg-gray-800 rounded-lg p-8 max-w-md">
          <h3 className="text-xl font-bold text-red-600 mb-4">Error</h3>
          <p className="text-gray-600 dark:text-gray-400">{error}</p>
          <button
            onClick={onClose}
            className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
          >
            Close
          </button>
        </div>
      </div>
    )
  }

  const getScoreColor = (score: number) => {
    if (score >= 70) return 'text-red-600'
    if (score >= 40) return 'text-yellow-600'
    return 'text-green-600'
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white dark:bg-gray-800 rounded-lg max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 p-6 flex justify-between items-center">
          <div>
            <h2 className="text-3xl font-bold text-gray-900 dark:text-white">
              {data.ticker}
            </h2>
            <p className="text-gray-600 dark:text-gray-400">
              ${data.price.toFixed(2)}
            </p>
          </div>
          <div className="text-right">
            <p className="text-sm text-gray-600 dark:text-gray-400">Squeeze Score</p>
            <p className={`text-4xl font-bold ${getScoreColor(data.squeeze_score)}`}>
              {data.squeeze_score.toFixed(1)}
            </p>
          </div>
        </div>

        <div className="p-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            <div className="bg-gray-50 dark:bg-gray-900 p-4 rounded-lg">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">
                Short Interest Stats
              </h3>
              <dl className="space-y-2">
                <div className="flex justify-between">
                  <dt className="text-gray-600 dark:text-gray-400">Short % of Float</dt>
                  <dd className="font-medium text-gray-900 dark:text-white">
                    {data.stats.short_percent_float.toFixed(2)}%
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-gray-600 dark:text-gray-400">Days to Cover</dt>
                  <dd className="font-medium text-gray-900 dark:text-white">
                    {data.stats.days_to_cover.toFixed(2)}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-gray-600 dark:text-gray-400">Float (M)</dt>
                  <dd className="font-medium text-gray-900 dark:text-white">
                    {data.stats.float_millions.toFixed(2)}M
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-gray-600 dark:text-gray-400">Shares Short (M)</dt>
                  <dd className="font-medium text-gray-900 dark:text-white">
                    {(data.stats.shares_short / 1_000_000).toFixed(2)}M
                  </dd>
                </div>
              </dl>
            </div>

            <div className="bg-gray-50 dark:bg-gray-900 p-4 rounded-lg">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">
                Key Features
              </h3>
              <dl className="space-y-2">
                {Object.entries(data.features)
                  .slice(0, 8)
                  .map(([key, value]) => (
                    <div key={key} className="flex justify-between text-sm">
                      <dt className="text-gray-600 dark:text-gray-400">
                        {key.replace(/_/g, ' ')}
                      </dt>
                      <dd className="font-medium text-gray-900 dark:text-white">
                        {value.toFixed(2)}
                      </dd>
                    </div>
                  ))}
              </dl>
            </div>
          </div>

          <div className="bg-gray-50 dark:bg-gray-900 p-4 rounded-lg mb-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">
              Recent Price History (Last 30 Days)
            </h3>
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-gray-200 dark:bg-gray-800">
                  <tr>
                    <th className="px-3 py-2 text-left">Date</th>
                    <th className="px-3 py-2 text-right">Open</th>
                    <th className="px-3 py-2 text-right">High</th>
                    <th className="px-3 py-2 text-right">Low</th>
                    <th className="px-3 py-2 text-right">Close</th>
                    <th className="px-3 py-2 text-right">Volume</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                  {data.ohlcv.slice(-10).reverse().map((row, idx) => (
                    <tr key={idx}>
                      <td className="px-3 py-2 text-gray-900 dark:text-white">
                        {new Date(row.date).toLocaleDateString()}
                      </td>
                      <td className="px-3 py-2 text-right text-gray-900 dark:text-white">
                        ${row.open.toFixed(2)}
                      </td>
                      <td className="px-3 py-2 text-right text-gray-900 dark:text-white">
                        ${row.high.toFixed(2)}
                      </td>
                      <td className="px-3 py-2 text-right text-gray-900 dark:text-white">
                        ${row.low.toFixed(2)}
                      </td>
                      <td className="px-3 py-2 text-right text-gray-900 dark:text-white">
                        ${row.close.toFixed(2)}
                      </td>
                      <td className="px-3 py-2 text-right text-gray-900 dark:text-white">
                        {(row.volume / 1_000_000).toFixed(2)}M
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <button
            onClick={onClose}
            className="w-full bg-gray-600 hover:bg-gray-700 text-white font-medium py-3 px-4 rounded-lg transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
