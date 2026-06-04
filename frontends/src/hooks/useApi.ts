import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { stocksApi, portfolioApi, analyticsApi, recommendationsApi, pipelinesApi } from '../api/client'

// ─── Stocks ─────────────────────────────────────────────
export const useStocks = () =>
  useQuery({ queryKey: ['stocks'], queryFn: stocksApi.list })

export const useStock = (id: string) =>
  useQuery({ queryKey: ['stock', id], queryFn: () => stocksApi.get(id), enabled: !!id })

export const useStockPrices = (id: string, params?: { start?: string; end?: string }) =>
  useQuery({
    queryKey: ['stockPrices', id, params],
    queryFn: () => stocksApi.getPrices(id, params),
    enabled: !!id,
  })

export const useStockFinancials = (id: string) =>
  useQuery({ queryKey: ['stockFinancials', id], queryFn: () => stocksApi.getFinancials(id), enabled: !!id })

export const useStockIndicators = (id: string) =>
  useQuery({ queryKey: ['stockIndicators', id], queryFn: () => stocksApi.getIndicators(id), enabled: !!id })

export const useCreateStock = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: stocksApi.create,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['stocks'] }),
  })
}

export const useDeleteStock = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: stocksApi.delete,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['stocks'] }),
  })
}

// ─── Portfolio ──────────────────────────────────────────
export const useHoldings = () =>
  useQuery({ queryKey: ['holdings'], queryFn: portfolioApi.getHoldings, refetchInterval: 30_000 })

export const useTransactions = (params?: { stock_id?: string; limit?: number }) =>
  useQuery({ queryKey: ['transactions', params], queryFn: () => portfolioApi.getTransactions(params) })

export const usePortfolioSummary = () =>
  useQuery({ queryKey: ['portfolioSummary'], queryFn: portfolioApi.getSummary, refetchInterval: 30_000 })

export const useAddTransaction = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: portfolioApi.addTransaction,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['holdings'] })
      qc.invalidateQueries({ queryKey: ['transactions'] })
      qc.invalidateQueries({ queryKey: ['portfolioSummary'] })
      qc.invalidateQueries({ queryKey: ['analytics'] })
    },
  })
}

// ─── Analytics ──────────────────────────────────────────
export const usePortfolioAnalytics = () =>
  useQuery({ queryKey: ['analytics'], queryFn: analyticsApi.getPortfolio, refetchInterval: 30_000 })

export const useSectorAllocation = () =>
  useQuery({ queryKey: ['sectors'], queryFn: analyticsApi.getSectors })

export const useConcentrationRisk = () =>
  useQuery({ queryKey: ['concentration'], queryFn: analyticsApi.getConcentration })

// ─── Recommendations ────────────────────────────────────
export const useRecommendations = () =>
  useQuery({ queryKey: ['recommendations'], queryFn: recommendationsApi.getAll })

export const useRecommendation = (stockId: string) =>
  useQuery({
    queryKey: ['recommendation', stockId],
    queryFn: () => recommendationsApi.get(stockId),
    enabled: !!stockId,
  })

export const useRefreshRecommendations = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: recommendationsApi.refresh,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['recommendations'] }),
  })
}

// ─── Pipelines ──────────────────────────────────────────
export const useRunLivePrices = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: pipelinesApi.runLivePrices,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['holdings'] })
      qc.invalidateQueries({ queryKey: ['analytics'] })
      qc.invalidateQueries({ queryKey: ['portfolioSummary'] })
      qc.invalidateQueries({ queryKey: ['pipelineStatus'] })
    },
  })
}

export const usePipelineStatus = () =>
  useQuery({ queryKey: ['pipelineStatus'], queryFn: pipelinesApi.getStatus, refetchInterval: 60_000 })

export const useRunMarketData = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: pipelinesApi.runMarketData,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['holdings'] })
      qc.invalidateQueries({ queryKey: ['analytics'] })
      qc.invalidateQueries({ queryKey: ['pipelineStatus'] })
    },
  })
}

export const useRunAnalytics = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: pipelinesApi.runAnalytics,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['analytics'] })
      qc.invalidateQueries({ queryKey: ['pipelineStatus'] })
    },
  })
}

export const useRunRecommendations = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: pipelinesApi.runRecommendations,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['recommendations'] })
      qc.invalidateQueries({ queryKey: ['pipelineStatus'] })
    },
  })
}
