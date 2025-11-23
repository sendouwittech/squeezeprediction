'use client'

import { useEffect, useState } from 'react'

interface TrainingProgressProps {
  jobId: string
  onComplete: () => void
}

interface ProgressData {
  job_id: string
  status: string
  progress: number
  stage: string
  metrics?: any
  error?: string
}

export default function TrainingProgress({ jobId, onComplete }: TrainingProgressProps) {
  const [progress, setProgress] = useState<ProgressData | null>(null)
  const [isPolling, setIsPolling] = useState(true)

  useEffect(() => {
    let eventSource: EventSource | null = null

    // Use Server-Sent Events for real-time updates
    const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'

    try {
      eventSource = new EventSource(`${backendUrl}/training/train/stream/${jobId}`)

      eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data)
        setProgress(data)

        if (data.status === 'completed' || data.status === 'failed') {
          setIsPolling(false)
          eventSource?.close()

          if (data.status === 'completed') {
            setTimeout(onComplete, 2000) // Show success for 2 seconds
          }
        }
      }

      eventSource.onerror = () => {
        eventSource?.close()
        // Fallback to polling if SSE fails
        startPolling()
      }
    } catch (error) {
      // Fallback to polling
      startPolling()
    }

    function startPolling() {
      const interval = setInterval(async () => {
        try {
          const response = await fetch(`${backendUrl}/training/train/progress/${jobId}`)
          if (response.ok) {
            const data = await response.json()
            setProgress(data)

            if (data.status === 'completed' || data.status === 'failed') {
              clearInterval(interval)
              setIsPolling(false)

              if (data.status === 'completed') {
                setTimeout(onComplete, 2000)
              }
            }
          }
        } catch (error) {
          console.error('Polling error:', error)
        }
      }, 1000)

      return () => clearInterval(interval)
    }

    return () => {
      eventSource?.close()
      setIsPolling(false)
    }
  }, [jobId, onComplete])

  if (!progress) {
    return (
      <div className="text-center py-8">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
        <p className="mt-4 text-gray-600 dark:text-gray-400">Initializing training...</p>
      </div>
    )
  }

  const getStatusColor = () => {
    switch (progress.status) {
      case 'completed': return 'text-green-600'
      case 'failed': return 'text-red-600'
      default: return 'text-blue-600'
    }
  }

  const getStatusIcon = () => {
    switch (progress.status) {
      case 'completed': return '✓'
      case 'failed': return '✗'
      default: return '⟳'
    }
  }

  return (
    <div className="space-y-6">
      {/* Status Header */}
      <div className="text-center">
        <div className={`text-6xl mb-4 ${progress.status === 'running' ? 'animate-pulse' : ''}`}>
          {getStatusIcon()}
        </div>
        <h3 className={`text-2xl font-bold ${getStatusColor()}`}>
          {progress.status === 'completed' ? 'Training Completed!' :
           progress.status === 'failed' ? 'Training Failed' :
           'Training in Progress'}
        </h3>
        <p className="text-gray-600 dark:text-gray-400 mt-2">
          {progress.stage}
        </p>
      </div>

      {/* Progress Bar */}
      <div>
        <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-2">
          <span>Progress</span>
          <span>{progress.progress}%</span>
        </div>
        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-4 overflow-hidden">
          <div
            className={`h-full transition-all duration-500 ${
              progress.status === 'completed' ? 'bg-green-600' :
              progress.status === 'failed' ? 'bg-red-600' :
              'bg-blue-600'
            }`}
            style={{ width: `${progress.progress}%` }}
          />
        </div>
      </div>

      {/* Error Message */}
      {progress.error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
          <h4 className="font-semibold text-red-900 dark:text-red-200 mb-2">
            Error Details:
          </h4>
          <p className="text-sm text-red-800 dark:text-red-300">
            {progress.error}
          </p>
        </div>
      )}

      {/* Metrics */}
      {progress.metrics && (
        <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4">
          <h4 className="font-semibold text-green-900 dark:text-green-200 mb-3">
            Training Results:
          </h4>

          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <p className="text-sm text-green-800 dark:text-green-300">Model AUC</p>
              <p className="text-2xl font-bold text-green-900 dark:text-green-100">
                {progress.metrics.auc?.toFixed(4) || 'N/A'}
              </p>
            </div>
            <div>
              <p className="text-sm text-green-800 dark:text-green-300">Training Samples</p>
              <p className="text-2xl font-bold text-green-900 dark:text-green-100">
                {progress.metrics.samples || 'N/A'}
              </p>
            </div>
          </div>

          {progress.metrics.top_features && (
            <div>
              <p className="text-sm font-semibold text-green-900 dark:text-green-200 mb-2">
                Top Features:
              </p>
              <div className="space-y-1">
                {progress.metrics.top_features.slice(0, 5).map((feat: any, idx: number) => (
                  <div key={idx} className="flex justify-between text-sm">
                    <span className="text-green-800 dark:text-green-300">
                      {feat.feature}
                    </span>
                    <span className="font-medium text-green-900 dark:text-green-100">
                      {(feat.importance * 100).toFixed(1)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {progress.metrics.model_name && (
            <div className="mt-4 pt-4 border-t border-green-200 dark:border-green-700">
              <p className="text-sm text-green-800 dark:text-green-300">
                Model saved as: <span className="font-mono font-semibold">{progress.metrics.model_name}</span>
              </p>
            </div>
          )}
        </div>
      )}

      {/* Job ID */}
      <div className="text-center">
        <p className="text-xs text-gray-500 dark:text-gray-400">
          Job ID: {jobId}
        </p>
      </div>
    </div>
  )
}
