import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

// ─── Stock API ──────────────────────────────────────────
export const stocksApi = {
  create: (data: { ticker: string; exchange?: string }) =>
    api.post('/stocks', data).then(r => r.data),

  list: () =>
    api.get('/stocks').then(r => r.data),

  search: (q: string) =>
    api.get('/stocks/search', { params: { q } }).then(r => r.data),

  get: (id: string) =>
    api.get(`/stocks/${id}`).then(r => r.data),

  getPrices: (id: string, params?: { start?: string; end?: string }) =>
    api.get(`/stocks/${id}/prices`, { params }).then(r => r.data),

  getFinancials: (id: string) =>
    api.get(`/stocks/${id}/financials`).then(r => r.data),

  getIndicators: (id: string) =>
    api.get(`/stocks/${id}/indicators`).then(r => r.data),

  delete: (id: string) =>
    api.delete(`/stocks/${id}`).then(r => r.data),
}

// ─── Portfolio API ──────────────────────────────────────
export const portfolioApi = {
  getHoldings: () =>
    api.get('/portfolio/holdings').then(r => r.data),

  addTransaction: (data: {
    stock_id: string
    type: 'BUY' | 'SELL'
    quantity: number
    price: number
    fees?: number
    transacted_at: string
    notes?: string
  }) =>
    api.post('/portfolio/transactions', data).then(r => r.data),

  getTransactions: (params?: { stock_id?: string; limit?: number }) =>
    api.get('/portfolio/transactions', { params }).then(r => r.data),

  getSummary: () =>
    api.get('/portfolio/summary').then(r => r.data),
}

// ─── Analytics API ──────────────────────────────────────
export const analyticsApi = {
  getPortfolio: () =>
    api.get('/analytics/portfolio').then(r => r.data),

  getSectors: () =>
    api.get('/analytics/sectors').then(r => r.data),

  getConcentration: () =>
    api.get('/analytics/concentration').then(r => r.data),

  getPerformance: (period?: string) =>
    api.get('/analytics/performance', { params: { period } }).then(r => r.data),
}

// ─── Recommendations API ────────────────────────────────
export const recommendationsApi = {
  getAll: () =>
    api.get('/recommendations').then(r => r.data),

  get: (stockId: string) =>
    api.get(`/recommendations/${stockId}`).then(r => r.data),

  refresh: () =>
    api.post('/recommendations/refresh').then(r => r.data),
}

// ─── Pipelines API ──────────────────────────────────────
export const pipelinesApi = {
  runLivePrices: () =>
    api.post('/pipelines/live-prices/run').then(r => r.data),

  runMarketData: () =>
    api.post('/pipelines/market-data/run').then(r => r.data),

  runAnalytics: () =>
    api.post('/pipelines/analytics/run').then(r => r.data),

  runRecommendations: () =>
    api.post('/pipelines/recommendations/run').then(r => r.data),

  getStatus: () =>
    api.get('/pipelines/status').then(r => r.data),
}

export default api
