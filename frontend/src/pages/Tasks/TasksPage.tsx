import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import {
  Card, Button, Modal, Form, Input, Select, DatePicker, Space, Tag, Typography,
  message, Popconfirm, Progress, Empty
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import type { RootState, AppDispatch } from '@/store'
import {
  fetchKanban, createTask, updateTask, deleteTask,
  setCurrentTask, type Task, type TaskStatus, type TaskPriority
} from '@/store/slices/taskSlice'
import { fetchProjects } from '@/store/slices/projectSlice'

const { Title, Text } = Typography
const { TextArea } = Input

const priorityConfig: Record<TaskPriority, { color: string; label: string }> = {
  p0: { color: 'red', label: 'P0 紧急' },
  p1: { color: 'orange', label: 'P1 重要' },
  p2: { color: 'green', label: 'P2 普通' },
}

const statusConfig: Record<TaskStatus, { title: string; color: string }> = {
  todo: { title: '待办', color: '#d9d9d9' },
  doing: { title: '进行中', color: '#1677ff' },
  review: { title: '待验收', color: '#faad14' },
  done: { title: '已完成', color: '#52c41a' },
  hold: { title: '暂停', color: '#8c8c8c' },
}

export default function TasksPage() {
  const dispatch = useDispatch<AppDispatch>()
  const { kanbanColumns, loading, currentTask } = useSelector((state: RootState) => state.task)
  const { projects } = useSelector((state: RootState) => state.project)
  const [modalVisible, setModalVisible] = useState(false)
  const [form] = Form.useForm()

  useEffect(() => {
    dispatch(fetchKanban({ my_tasks: true }))
    dispatch(fetchProjects({}))
  }, [dispatch])

  const handleCreate = () => {
    dispatch(setCurrentTask(null))
    form.resetFields()
    setModalVisible(true)
  }

  const handleEdit = (task: Task) => {
    dispatch(setCurrentTask(task))
    form.setFieldsValue({
      title: task.title,
      description: task.description,
      project_id: task.project_id,
      priority: task.priority,
      due_date: task.due_date ? dayjs(task.due_date) : null,
      definition_of_done: task.definition_of_done,
      estimated_hours: task.estimated_hours,
    })
    setModalVisible(true)
  }

  const handleDelete = async (id: string) => {
    try {
      await dispatch(deleteTask(id)).unwrap()
      message.success('删除成功')
      dispatch(fetchKanban({ my_tasks: true }))
    } catch {
      message.error('删除失败')
    }
  }

  const handleStatusChange = async (task: Task, newStatus: TaskStatus) => {
    try {
      await dispatch(updateTask({ id: task.id, data: { status: newStatus } })).unwrap()
      dispatch(fetchKanban({ my_tasks: true }))
    } catch {
      message.error('状态更新失败')
    }
  }

  const handleSubmit = async (values: any) => {
    const data = {
      ...values,
      due_date: values.due_date?.format('YYYY-MM-DD'),
    }

    try {
      if (currentTask) {
        await dispatch(updateTask({ id: currentTask.id, data })).unwrap()
        message.success('更新成功')
      } else {
        await dispatch(createTask(data)).unwrap()
        message.success('创建成功')
      }
      setModalVisible(false)
      form.resetFields()
      dispatch(fetchKanban({ my_tasks: true }))
    } catch {
      message.error('操作失败')
    }
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 24 }}>
        <Title level={4}>任务看板</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          新建任务
        </Button>
      </div>

      <div style={{ display: 'flex', gap: 16, overflowX: 'auto', paddingBottom: 16 }}>
        {(['todo', 'doing', 'review', 'done'] as TaskStatus[]).map((status) => {
          const column = kanbanColumns.find(c => c.status === status)
          const config = statusConfig[status]
          
          return (
            <Card
              key={status}
              title={
                <Space>
                  <div style={{ width: 8, height: 8, borderRadius: '50%', background: config.color }} />
                  {config.title}
                  <Tag>{column?.count || 0}</Tag>
                </Space>
              }
              style={{ minWidth: 280, maxWidth: 320, flex: 1 }}
              bodyStyle={{ padding: 12 }}
            >
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, minHeight: 200 }}>
                {column?.tasks.length === 0 ? (
                  <Empty description="暂无任务" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                ) : (
                  column?.tasks.map((task) => (
                    <TaskCard
                      key={task.id}
                      task={task}
                      onEdit={handleEdit}
                      onDelete={handleDelete}
                      onStatusChange={handleStatusChange}
                    />
                  ))
                )}
              </div>
            </Card>
          )
        })}
      </div>

      <Modal
        title={currentTask ? '编辑任务' : '新建任务'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{ priority: 'p2' }}
        >
          <Form.Item
            name="title"
            label="任务标题"
            rules={[{ required: true, message: '请输入任务标题' }]}
            extra="建议以动词开头：整理/撰写/对齐/推进/复盘"
          >
            <Input placeholder="例如：撰写接口设计文档" />
          </Form.Item>

          <Form.Item name="description" label="详细描述">
            <TextArea rows={3} placeholder="任务的详细说明" />
          </Form.Item>

          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="project_id" label="所属项目" style={{ flex: 1 }}>
              <Select
                placeholder="选择项目"
                allowClear
                options={projects.map(p => ({ value: p.id, label: p.name }))}
              />
            </Form.Item>

            <Form.Item name="priority" label="优先级" style={{ width: 150 }}>
              <Select>
                {Object.entries(priorityConfig).map(([key, config]) => (
                  <Select.Option key={key} value={key}>
                    <Tag color={config.color}>{config.label}</Tag>
                  </Select.Option>
                ))}
              </Select>
            </Form.Item>
          </div>

          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="due_date" label="截止日期" style={{ flex: 1 }}>
              <DatePicker style={{ width: '100%' }} />
            </Form.Item>

            <Form.Item name="estimated_hours" label="预估工时" style={{ width: 150 }}>
              <Select placeholder="预估" allowClear>
                {[1, 2, 4, 8, 16, 24, 40].map(h => (
                  <Select.Option key={h} value={h}>{h}h</Select.Option>
                ))}
              </Select>
            </Form.Item>
          </div>

          <Form.Item name="definition_of_done" label="验收标准">
            <TextArea rows={2} placeholder="什么情况下算完成？" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                {currentTask ? '保存' : '创建'}
              </Button>
              <Button onClick={() => setModalVisible(false)}>取消</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

function TaskCard({
  task,
  onEdit,
  onDelete,
  onStatusChange,
}: {
  task: Task
  onEdit: (task: Task) => void
  onDelete: (id: string) => void
  onStatusChange: (task: Task, status: TaskStatus) => void
}) {
  const priorityConf = priorityConfig[task.priority]
  const isOverdue = task.due_date && dayjs(task.due_date).isBefore(dayjs(), 'day') && task.status !== 'done'

  return (
    <Card
      size="small"
      className="card-hover"
      style={{ cursor: 'pointer' }}
      onClick={() => onEdit(task)}
    >
      <div style={{ marginBottom: 8 }}>
        <Tag color={priorityConf.color} style={{ marginRight: 4 }}>{priorityConf.label}</Tag>
        {task.project_name && <Tag>{task.project_name}</Tag>}
      </div>
      
      <Text strong style={{ display: 'block', marginBottom: 8 }}>{task.title}</Text>
      
      {task.progress > 0 && task.progress < 100 && (
        <Progress percent={task.progress} size="small" style={{ marginBottom: 8 }} />
      )}
      
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Space size={4}>
          {task.assignee_name && <Text type="secondary">@{task.assignee_name}</Text>}
          {task.due_date && (
            <Text type={isOverdue ? 'danger' : 'secondary'}>
              {dayjs(task.due_date).format('MM/DD')}
            </Text>
          )}
        </Space>
        
        <Space size={0} onClick={e => e.stopPropagation()}>
          <Popconfirm title="确定删除？" onConfirm={() => onDelete(task.id)}>
            <Button type="text" size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      </div>
    </Card>
  )
}

