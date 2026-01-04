import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { projectAPI } from '@/services/api'

export type ProjectStatus = 'planning' | 'active' | 'completed' | 'hold' | 'cancelled'

export interface Project {
  id: string
  name: string
  code: string
  background?: string
  goal: string
  organization_id?: string
  owner_id: string
  status: ProjectStatus
  progress: number
  start_date?: string
  end_date?: string
  milestones?: any[]
  deliverables?: any[]
  risks?: string
  retrospective?: string
  created_at: string
  updated_at: string
  completed_at?: string
  task_count?: number
  completed_task_count?: number
  total_hours?: number
}

interface ProjectState {
  projects: Project[]
  currentProject: Project | null
  loading: boolean
  error: string | null
  total: number
}

const initialState: ProjectState = {
  projects: [],
  currentProject: null,
  loading: false,
  error: null,
  total: 0,
}

export const fetchProjects = createAsyncThunk(
  'project/fetchProjects',
  async (params: { status?: ProjectStatus }, { rejectWithValue }) => {
    try {
      return await projectAPI.getProjects(params)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '获取项目列表失败')
    }
  }
)

export const fetchProject = createAsyncThunk(
  'project/fetchProject',
  async (id: string, { rejectWithValue }) => {
    try {
      return await projectAPI.getProject(id)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '获取项目详情失败')
    }
  }
)

export const createProject = createAsyncThunk(
  'project/create',
  async (data: Partial<Project>, { rejectWithValue }) => {
    try {
      return await projectAPI.createProject(data)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '创建项目失败')
    }
  }
)

export const updateProject = createAsyncThunk(
  'project/update',
  async ({ id, data }: { id: string; data: Partial<Project> }, { rejectWithValue }) => {
    try {
      return await projectAPI.updateProject(id, data)
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '更新项目失败')
    }
  }
)

export const deleteProject = createAsyncThunk(
  'project/delete',
  async (id: string, { rejectWithValue }) => {
    try {
      await projectAPI.deleteProject(id)
      return id
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || '删除项目失败')
    }
  }
)

const projectSlice = createSlice({
  name: 'project',
  initialState,
  reducers: {
    setCurrentProject: (state, action) => {
      state.currentProject = action.payload
    },
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch projects
      .addCase(fetchProjects.pending, (state) => {
        state.loading = true
      })
      .addCase(fetchProjects.fulfilled, (state, action) => {
        state.loading = false
        state.projects = action.payload.items
        state.total = action.payload.total
      })
      .addCase(fetchProjects.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
      })
      // Fetch single project
      .addCase(fetchProject.fulfilled, (state, action) => {
        state.currentProject = action.payload
      })
      // Create project
      .addCase(createProject.fulfilled, (state, action) => {
        state.projects.unshift(action.payload)
      })
      // Update project
      .addCase(updateProject.fulfilled, (state, action) => {
        const index = state.projects.findIndex(p => p.id === action.payload.id)
        if (index !== -1) {
          state.projects[index] = action.payload
        }
        if (state.currentProject?.id === action.payload.id) {
          state.currentProject = action.payload
        }
      })
      // Delete project
      .addCase(deleteProject.fulfilled, (state, action) => {
        state.projects = state.projects.filter(p => p.id !== action.payload)
      })
  },
})

export const { setCurrentProject, clearError } = projectSlice.actions
export default projectSlice.reducer

