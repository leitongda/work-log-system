import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import {
  Card, Form, Input, Select, Button, Tag, Space, List, Typography,
  DatePicker, InputNumber, Divider, message, Popconfirm, Empty
} from 'antd'
import {
  PlusOutlined, CheckCircleOutlined, SyncOutlined,
  ExclamationCircleOutlined, DeleteOutlined, EditOutlined
} from '@ant-design/icons'
import dayjs from 'dayjs'
import type { RootState, AppDispatch } from '@/store'
import {
  fetchTodayLogs, createLog, updateLog, deleteLog,
  setCurrentLog, type DailyLog, type LogStatus
} from '@/store/slices/dailyLogSlice'
import { fetchProjects } from '@/store/slices/projectSlice'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input

const statusOptions = [
  { value: 'done', label: '已完成', color: 'success', icon: <CheckCircleOutlined /> },
  { value: 'in_progress', label: '进行中', color: 'processing', icon: <SyncOutlined spin /> },
  { value: 'blocked', label: '已阻塞', color: 'error', icon: <ExclamationCircleOutlined /> },
]

const tagOptions = ['执行', '会议', '沟通', '写作', '研究', '评审']

const timeOptions = [
  { value: 0.5, label: '0.5h' },
  { value: 1, label: '1h' },
  { value: 2, label: '2h' },
  { value: 4, label: '4h' },
  { value: 8, label: '8h' },
]

export default function DailyLogPage() {
  const dispatch = useDispatch<AppDispatch>()
  const { todayLogs, loading, currentLog } = useSelector((state: RootState) => state.dailyLog)
  const { projects } = useSelector((state: RootState) => state.project)
  const [form] = Form.useForm()
  const [isEditing, setIsEditing] = useState(false)

  useEffect(() => {
    dispatch(fetchTodayLogs())
    dispatch(fetchProjects({}))
  }, [dispatch])

  const handleSubmit = async (values: any) => {
    const data = {
      ...values,
      log_date: dayjs().format('YYYY-MM-DD'),
    }

    try {
      if (isEditing && currentLog) {
        await dispatch(updateLog({ id: currentLog.id, data })).unwrap()
        message.success('更新成功')
      } else {
        await dispatch(createLog(data)).unwrap()
        message.success('记录成功')
      }
      form.resetFields()
      setIsEditing(false)
      dispatch(setCurrentLog(null))
      dispatch(fetchTodayLogs())
    } catch (error) {
      message.error('操作失败')
    }
  }

  const handleEdit = (log: DailyLog) => {
    dispatch(setCurrentLog(log))
    form.setFieldsValue({
      content: log.content,
      output: log.output,
      time_spent: log.time_spent,
      status: log.status,
      blocker: log.blocker,
      next_step: log.next_step,
      tags: log.tags,
      project_id: log.project_id,
    })
    setIsEditing(true)
  }

  const handleDelete = async (id: string) => {
    try {
      await dispatch(deleteLog(id)).unwrap()
      message.success('删除成功')
    } catch {
      message.error('删除失败')
    }
  }

  const handleCancel = () => {
    form.resetFields()
    setIsEditing(false)
    dispatch(setCurrentLog(null))
  }

  const getStatusIcon = (status: LogStatus) => {
    const option = statusOptions.find(s => s.value === status)
    return option?.icon
  }

  const getStatusColor = (status: LogStatus) => {
    const option = statusOptions.find(s => s.value === status)
    return option?.color
  }

  // Group logs by status
  const doneLogs = todayLogs.filter(log => log.status === 'done')
  const inProgressLogs = todayLogs.filter(log => log.status === 'in_progress')
  const blockedLogs = todayLogs.filter(log => log.status === 'blocked')

  const totalHours = todayLogs.reduce((sum, log) => sum + (log.time_spent || 0), 0)

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <Title level={4} style={{ marginBottom: 4 }}>
            📅 {dayjs().format('YYYY年M月D日 dddd')}
          </Title>
          <Text type="secondary">
            今日耗时：{totalHours}h | 完成：{doneLogs.length} | 进行中：{inProgressLogs.length} | 阻塞：{blockedLogs.length}
          </Text>
        </div>
        <DatePicker defaultValue={dayjs()} disabled />
      </div>

      {/* Input Form */}
      <Card
        title={isEditing ? '编辑记录' : '添加记录'}
        style={{ marginBottom: 24 }}
        extra={isEditing && <Button onClick={handleCancel}>取消编辑</Button>}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{ status: 'done' }}
        >
          <Form.Item
            name="content"
            label="工作内容"
            rules={[{ required: true, message: '请输入工作内容' }]}
          >
            <TextArea
              rows={2}
              placeholder="今天做了什么？（必填）"
              maxLength={1000}
              showCount
            />
          </Form.Item>

          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
            <Form.Item name="project_id" label="关联项目" style={{ flex: 1, minWidth: 200 }}>
              <Select
                placeholder="选择项目"
                allowClear
                options={projects.map(p => ({ value: p.id, label: p.name }))}
              />
            </Form.Item>

            <Form.Item name="time_spent" label="耗时" style={{ width: 120 }}>
              <Select placeholder="耗时" allowClear>
                {timeOptions.map(opt => (
                  <Select.Option key={opt.value} value={opt.value}>{opt.label}</Select.Option>
                ))}
              </Select>
            </Form.Item>

            <Form.Item name="status" label="状态" style={{ width: 140 }}>
              <Select>
                {statusOptions.map(opt => (
                  <Select.Option key={opt.value} value={opt.value}>
                    <Space>
                      {opt.icon}
                      {opt.label}
                    </Space>
                  </Select.Option>
                ))}
              </Select>
            </Form.Item>

            <Form.Item name="tags" label="标签" style={{ flex: 1, minWidth: 200 }}>
              <Select mode="multiple" placeholder="选择标签" allowClear>
                {tagOptions.map(tag => (
                  <Select.Option key={tag} value={tag}>{tag}</Select.Option>
                ))}
              </Select>
            </Form.Item>
          </div>

          <Form.Item name="output" label="产出/链接">
            <Input placeholder="文档链接、PR地址、会议纪要等" />
          </Form.Item>

          <Form.Item
            noStyle
            shouldUpdate={(prevValues, currentValues) => prevValues.status !== currentValues.status}
          >
            {({ getFieldValue }) =>
              getFieldValue('status') === 'in_progress' ? (
                <Form.Item name="next_step" label="下一步">
                  <Input placeholder="接下来要做什么？" />
                </Form.Item>
              ) : null
            }
          </Form.Item>

          <Form.Item
            noStyle
            shouldUpdate={(prevValues, currentValues) => prevValues.status !== currentValues.status}
          >
            {({ getFieldValue }) =>
              getFieldValue('status') === 'blocked' ? (
                <Form.Item name="blocker" label="阻塞点">
                  <Input placeholder="是什么阻塞了？需要谁帮助？" />
                </Form.Item>
              ) : null
            }
          </Form.Item>

          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} icon={<PlusOutlined />}>
              {isEditing ? '保存修改' : '保存'}
            </Button>
          </Form.Item>
        </Form>
      </Card>

      {/* Today's Logs */}
      <div style={{ display: 'grid', gap: 16, gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))' }}>
        {/* Done */}
        <Card
          title={<Space><CheckCircleOutlined style={{ color: '#52c41a' }} /> 已完成 ({doneLogs.length})</Space>}
          size="small"
        >
          <LogList logs={doneLogs} onEdit={handleEdit} onDelete={handleDelete} />
        </Card>

        {/* In Progress */}
        <Card
          title={<Space><SyncOutlined spin style={{ color: '#1677ff' }} /> 进行中 ({inProgressLogs.length})</Space>}
          size="small"
        >
          <LogList logs={inProgressLogs} onEdit={handleEdit} onDelete={handleDelete} />
        </Card>

        {/* Blocked */}
        <Card
          title={<Space><ExclamationCircleOutlined style={{ color: '#ff4d4f' }} /> 已阻塞 ({blockedLogs.length})</Space>}
          size="small"
        >
          <LogList logs={blockedLogs} onEdit={handleEdit} onDelete={handleDelete} />
        </Card>
      </div>
    </div>
  )
}

function LogList({
  logs,
  onEdit,
  onDelete,
}: {
  logs: DailyLog[]
  onEdit: (log: DailyLog) => void
  onDelete: (id: string) => void
}) {
  if (logs.length === 0) {
    return <Empty description="暂无记录" image={Empty.PRESENTED_IMAGE_SIMPLE} />
  }

  return (
    <List
      dataSource={logs}
      renderItem={(log) => (
        <List.Item
          actions={[
            <Button key="edit" type="text" size="small" icon={<EditOutlined />} onClick={() => onEdit(log)} />,
            <Popconfirm
              key="delete"
              title="确定删除？"
              onConfirm={() => onDelete(log.id)}
            >
              <Button type="text" size="small" danger icon={<DeleteOutlined />} />
            </Popconfirm>,
          ]}
        >
          <List.Item.Meta
            title={
              <Space wrap>
                <Text>{log.content}</Text>
                {log.time_spent && <Tag>{log.time_spent}h</Tag>}
              </Space>
            }
            description={
              <Space direction="vertical" size={4} style={{ width: '100%' }}>
                {log.project_name && <Text type="secondary">[{log.project_name}]</Text>}
                {log.output && <Text type="secondary">产出: {log.output}</Text>}
                {log.next_step && <Text type="secondary">下一步: {log.next_step}</Text>}
                {log.blocker && <Text type="danger">阻塞: {log.blocker}</Text>}
                {log.tags && log.tags.length > 0 && (
                  <Space wrap>
                    {log.tags.map(tag => <Tag key={tag}>{tag}</Tag>)}
                  </Space>
                )}
              </Space>
            }
          />
        </List.Item>
      )}
    />
  )
}

