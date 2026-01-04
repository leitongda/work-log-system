import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { taskAPI } from '@/services/api'

export type TaskPriority = 'p0' | 'p1' | 'p2'
export type TaskStatus = 'todo' | 'doing' | 'review' | 'done' | 'hold'

export interface Task {
  id: string
  title: string
  description?: string
  project_id?: string
  assignee_id?: string
  creator_id: string
  priority: TaskPriority
  status: TaskStatus
  due_date?: string
  definition_of_done?: string
  dependencies?: string
  output_links?: string[]
  progress: number
  estimated_hours?: number
  created_at: string
  updated_at: string
  completed_at?: string
  project_name?: string
  assignee_name?: string
  creator_name?: string
}

interface KanbanColumn {
  status: TaskStatus
  tasks: Task[]
  count: number
}

interface TaskState {
  tasks: Task[]
  kanbanColumns: KanbanColumn[]
  currentTask: Task | null
  loading: boolean
  error: string | null
  total: number
}

const initialState: TaskState = {
  tasks: [],
  kanbanColumns: [],
  currentTask: null,
  loading: false,
  error: null,
  total: 0,
}

export const fetchTasks = createAsyncThunk(
  'task/fetchTasks',
  async (params: { project_id?: string; my_tasks?: boolean; status?: TaskStatus }, { rejectWithValue }) => {
    try {
      return await taskAPI.getTasks(params)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '获取任务列表失败')
    }
  }
)

export const fetchKanban = createAsyncThunk(
  'task/fetchKanban',
  async (params: { project_id?: string; my_tasks?: boolean }, { rejectWithValue }) => {
    try {
      return await taskAPI.getKanban(params)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '获取看板数据失败')
    }
  }
)

export const createTask = createAsyncThunk(
  'task/create',
  async (data: Partial<Task>, { rejectWithValue }) => {
    try {
      return await taskAPI.createTask(data)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '创建任务失败')
    }
  }
)

export const updateTask = createAsyncThunk(
  'task/update',
  async ({ id, data }: { id: string; data: Partial<Task> }, { rejectWithValue }) => {
    try {
      return await taskAPI.updateTask(id, data)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '更新任务失败')
    }
  }
)

export const deleteTask = createAsyncThunk(
  'task/delete',
  async (id: string, { rejectWithValue }) => {
    try {
      await taskAPI.deleteTask(id)
      return id
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '删除任务失败')
    }
  }
)

const taskSlice = createSlice({
  name: 'task',
  initialState,
  reducers: {
    setCurrentTask: (state, action) => {
      state.currentTask = action.payload
    },
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch tasks
      .addCase(fetchTasks.pending, (state) => {
        state.loading = true
      })
      .addCase(fetchTasks.fulfilled, (state, action) => {
        state.loading = false
        state.tasks = action.payload.items
        state.total = action.payload.total
      })
      .addCase(fetchTasks.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
      })
      // Fetch kanban
      .addCase(fetchKanban.pending, (state) => {
        state.loading = true
      })
      .addCase(fetchKanban.fulfilled, (state, action) => {
        state.loading = false
        state.kanbanColumns = action.payload
      })
      .addCase(fetchKanban.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
      })
      // Create task
      .addCase(createTask.fulfilled, (state, action) => {
        state.tasks.unshift(action.payload)
      })
      // Update task
      .addCase(updateTask.fulfilled, (state, action) => {
        const index = state.tasks.findIndex(task => task.id === action.payload.id)
        if (index !== -1) {
          state.tasks[index] = action.payload
        }
      })
      // Delete task
      .addCase(deleteTask.fulfilled, (state, action) => {
        state.tasks = state.tasks.filter(task => task.id !== action.payload)
      })
  },
})

export const { setCurrentTask, clearError } = taskSlice.actions
export default taskSlice.reducer

