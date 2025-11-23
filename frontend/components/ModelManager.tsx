'use client'

import { useEffect, useState } from 'react'

interface Model {
  name: string
  path: string
  trained_date: string
  auc: number
  samples: number
  is_active: boolean
}

export default function ModelManager() {
  const [models, setModels] = useState<Model[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [selectedModel, setSelectedModel] = useState<string | null>(null)

  useEffect(() => {
    loadModels()
  }, [])

  const loadModels = async () => {
    try {
      const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'
      const response = await fetch(`${backendUrl}/training/models`)

      if (response.ok) {
        const data = await response.json()
        setModels(data)
      }
    } catch (error) {
      console.error('Error loading models:', error)
    } finally {
      setIsLoading(false)
    }
  }

  const handleActivateModel = async (modelName: string) => {
    try {
      const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'
      const response = await fetch(`${backendUrl}/training/models/${modelName}/activate`, {
        method: 'POST'
      })

      if (response.ok) {
        alert(`Model "${modelName}" is now active!`)
        loadModels() // Reload to update active status
      } else {
        throw new Error('Failed to activate model')
      }
    } catch (error) {
      console.error('Error activating model:', error)
      alert('Failed to activate model')
    }
  }

  const formatDate = (dateStr: string) => {
    if (!dateStr) return 'N/A'
    return new Date(dateStr).toLocaleDateString()
  }

  if (isLoading) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6">
        <div className="text-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading models...</p>
        </div>
      </div>
    )
  }

  if (models.length === 0) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6">
        <div className="text-center py-8 text-gray-500 dark:text-gray-400">
          No trained models found. Train a model using the "Train Model" tab.
        </div>
      </div>
    )
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-xl font-bold text-gray-900 dark:text-white">
            Model Management
          </h3>
          <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
            {models.length} trained model{models.length !== 1 ? 's' : ''} available
          </p>
        </div>
        <button
          onClick={loadModels}
          className="px-4 py-2 bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-300 dark:hover:bg-gray-600 transition-colors"
        >
          Refresh
        </button>
      </div>

      <div className="space-y-3">
        {models.map((model) => (
          <div
            key={model.name}
            className={`p-4 rounded-lg border-2 transition-all ${
              model.is_active
                ? 'border-green-500 bg-green-50 dark:bg-green-900/20'
                : 'border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900'
            }`}
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <h4 className="font-semibold text-gray-900 dark:text-white">
                    {model.name}
                  </h4>
                  {model.is_active && (
                    <span className="px-2 py-0.5 bg-green-600 text-white text-xs rounded-full">
                      Active
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-3 gap-4 text-sm">
                  <div>
                    <p className="text-gray-600 dark:text-gray-400">AUC Score</p>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {model.auc ? model.auc.toFixed(4) : 'N/A'}
                    </p>
                  </div>
                  <div>
                    <p className="text-gray-600 dark:text-gray-400">Samples</p>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {model.samples || 'N/A'}
                    </p>
                  </div>
                  <div>
                    <p className="text-gray-600 dark:text-gray-400">Trained</p>
                    <p className="font-medium text-gray-900 dark:text-white">
                      {formatDate(model.trained_date)}
                    </p>
                  </div>
                </div>
              </div>

              {!model.is_active && (
                <button
                  onClick={() => handleActivateModel(model.name)}
                  className="ml-4 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                >
                  Activate
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
