import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { dailyLogAPI } from '@/services/api'

export type LogStatus = 'done' | 'in_progress' | 'blocked'

export interface DailyLog {
  id: string
  user_id: string
  log_date: string
  content: string
  output?: string
  time_spent?: number
  status: LogStatus
  blocker?: string
  next_step?: string
  tags?: string[]
  project_id?: string
  task_id?: string
  is_valuable: boolean
  created_at: string
  updated_at: string
  project_name?: string
  task_title?: string
}

interface DailyLogState {
  logs: DailyLog[]
  todayLogs: DailyLog[]
  currentLog: DailyLog | null
  loading: boolean
  error: string | null
  total: number
  page: number
  pageSize: number
}

const initialState: DailyLogState = {
  logs: [],
  todayLogs: [],
  currentLog: null,
  loading: false,
  error: null,
  total: 0,
  page: 1,
  pageSize: 20,
}

export const fetchTodayLogs = createAsyncThunk(
  'dailyLog/fetchToday',
  async (_, { rejectWithValue }) => {
    try {
      return await dailyLogAPI.getTodayLogs()
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '获取今日日志失败')
    }
  }
)

export const fetchLogs = createAsyncThunk(
  'dailyLog/fetchLogs',
  async (params: { page?: number; start_date?: string; end_date?: string; project_id?: string }, { rejectWithValue }) => {
    try {
      return await dailyLogAPI.getLogs(params)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '获取日志列表失败')
    }
  }
)

export const createLog = createAsyncThunk(
  'dailyLog/create',
  async (data: Partial<DailyLog>, { rejectWithValue }) => {
    try {
      return await dailyLogAPI.createLog(data)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '创建日志失败')
    }
  }
)

export const updateLog = createAsyncThunk(
  'dailyLog/update',
  async ({ id, data }: { id: string; data: Partial<DailyLog> }, { rejectWithValue }) => {
    try {
      return await dailyLogAPI.updateLog(id, data)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '更新日志失败')
    }
  }
)

export const deleteLog = createAsyncThunk(
  'dailyLog/delete',
  async (id: string, { rejectWithValue }) => {
    try {
      await dailyLogAPI.deleteLog(id)
      return id
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '删除日志失败')
    }
  }
)

const dailyLogSlice = createSlice({
  name: 'dailyLog',
  initialState,
  reducers: {
    setCurrentLog: (state, action) => {
      state.currentLog = action.payload
    },
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch today logs
      .addCase(fetchTodayLogs.pending, (state) => {
        state.loading = true
      })
      .addCase(fetchTodayLogs.fulfilled, (state, action) => {
        state.loading = false
        state.todayLogs = action.payload
      })
      .addCase(fetchTodayLogs.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
      })
      // Fetch logs
      .addCase(fetchLogs.pending, (state) => {
        state.loading = true
      })
      .addCase(fetchLogs.fulfilled, (state, action) => {
        state.loading = false
        state.logs = action.payload.items
        state.total = action.payload.total
        state.page = action.payload.page
        state.pageSize = action.payload.page_size
      })
      .addCase(fetchLogs.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
      })
      // Create log
      .addCase(createLog.fulfilled, (state, action) => {
        state.todayLogs.unshift(action.payload)
      })
      // Update log
      .addCase(updateLog.fulfilled, (state, action) => {
        const index = state.todayLogs.findIndex(log => log.id === action.payload.id)
        if (index !== -1) {
          state.todayLogs[index] = action.payload
        }
        const logIndex = state.logs.findIndex(log => log.id === action.payload.id)
        if (logIndex !== -1) {
          state.logs[logIndex] = action.payload
        }
      })
      // Delete log
      .addCase(deleteLog.fulfilled, (state, action) => {
        state.todayLogs = state.todayLogs.filter(log => log.id !== action.payload)
        state.logs = state.logs.filter(log => log.id !== action.payload)
      })
  },
})

export const { setCurrentLog, clearError } = dailyLogSlice.actions
export default dailyLogSlice.reducer

