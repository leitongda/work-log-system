import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import {
  Card, Button, Modal, Form, Input, Select, DatePicker, Space, Tag, Typography,
  message, Popconfirm, Progress, Row, Col, Empty
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined, EyeOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import type { RootState, AppDispatch } from '@/store'
import {
  fetchProjects, createProject, updateProject, deleteProject,
  setCurrentProject, type Project, type ProjectStatus
} from '@/store/slices/projectSlice'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input
const { RangePicker } = DatePicker

const statusConfig: Record<ProjectStatus, { color: string; label: string }> = {
  planning: { color: 'default', label: '规划中' },
  active: { color: 'processing', label: '进行中' },
  completed: { color: 'success', label: '已完成' },
  hold: { color: 'warning', label: '已暂停' },
  cancelled: { color: 'error', label: '已取消' },
}

export default function ProjectsPage() {
  const dispatch = useDispatch<AppDispatch>()
  const { projects, loading, currentProject } = useSelector((state: RootState) => state.project)
  const [modalVisible, setModalVisible] = useState(false)
  const [detailVisible, setDetailVisible] = useState(false)
  const [form] = Form.useForm()
  const [statusFilter, setStatusFilter] = useState<ProjectStatus | undefined>()

  useEffect(() => {
    dispatch(fetchProjects({ status: statusFilter }))
  }, [dispatch, statusFilter])

  const handleCreate = () => {
    dispatch(setCurrentProject(null))
    form.resetFields()
    setModalVisible(true)
  }

  const handleEdit = (project: Project) => {
    dispatch(setCurrentProject(project))
    form.setFieldsValue({
      name: project.name,
      code: project.code,
      background: project.background,
      goal: project.goal,
      status: project.status,
      date_range: project.start_date && project.end_date
        ? [dayjs(project.start_date), dayjs(project.end_date)]
        : undefined,
      risks: project.risks,
    })
    setModalVisible(true)
  }

  const handleView = (project: Project) => {
    dispatch(setCurrentProject(project))
    setDetailVisible(true)
  }

  const handleDelete = async (id: string) => {
    try {
      await dispatch(deleteProject(id)).unwrap()
      message.success('删除成功')
    } catch {
      message.error('删除失败')
    }
  }

  const handleSubmit = async (values: any) => {
    const data = {
      ...values,
      start_date: values.date_range?.[0]?.format('YYYY-MM-DD'),
      end_date: values.date_range?.[1]?.format('YYYY-MM-DD'),
    }
    delete data.date_range

    try {
      if (currentProject) {
        await dispatch(updateProject({ id: currentProject.id, data })).unwrap()
        message.success('更新成功')
      } else {
        await dispatch(createProject(data)).unwrap()
        message.success('创建成功')
      }
      setModalVisible(false)
      form.resetFields()
    } catch {
      message.error('操作失败')
    }
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 24 }}>
        <Title level={4}>项目管理</Title>
        <Space>
          <Select
            placeholder="状态筛选"
            allowClear
            style={{ width: 120 }}
            value={statusFilter}
            onChange={setStatusFilter}
          >
            {Object.entries(statusConfig).map(([key, config]) => (
              <Select.Option key={key} value={key}>
                <Tag color={config.color}>{config.label}</Tag>
              </Select.Option>
            ))}
          </Select>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
            新建项目
          </Button>
        </Space>
      </div>

      {projects.length === 0 ? (
        <Empty description="暂无项目" />
      ) : (
        <Row gutter={[16, 16]}>
          {projects.map((project) => (
            <Col key={project.id} xs={24} sm={12} lg={8} xl={6}>
              <ProjectCard
                project={project}
                onView={handleView}
                onEdit={handleEdit}
                onDelete={handleDelete}
              />
            </Col>
          ))}
        </Row>
      )}

      {/* Create/Edit Modal */}
      <Modal
        title={currentProject ? '编辑项目' : '新建项目'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{ status: 'planning' }}
        >
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item
              name="name"
              label="项目名称"
              rules={[{ required: true, message: '请输入项目名称' }]}
              style={{ flex: 1 }}
            >
              <Input placeholder="项目名称" />
            </Form.Item>

            <Form.Item
              name="code"
              label="项目代码"
              rules={[{ required: true, message: '请输入项目代码' }]}
              style={{ width: 150 }}
            >
              <Input placeholder="如: PROJ-001" disabled={!!currentProject} />
            </Form.Item>
          </div>

          <Form.Item name="background" label="项目背景">
            <TextArea rows={2} placeholder="项目的背景和来源" />
          </Form.Item>

          <Form.Item
            name="goal"
            label="项目目标"
            rules={[{ required: true, message: '请输入项目目标' }]}
            extra="目标要可量化，便于后续复盘"
          >
            <TextArea rows={2} placeholder="目标要可量化" />
          </Form.Item>

          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="date_range" label="起止日期" style={{ flex: 1 }}>
              <RangePicker style={{ width: '100%' }} />
            </Form.Item>

            {currentProject && (
              <Form.Item name="status" label="状态" style={{ width: 150 }}>
                <Select>
                  {Object.entries(statusConfig).map(([key, config]) => (
                    <Select.Option key={key} value={key}>
                      <Tag color={config.color}>{config.label}</Tag>
                    </Select.Option>
                  ))}
                </Select>
              </Form.Item>
            )}
          </div>

          <Form.Item name="risks" label="风险与对策">
            <TextArea rows={2} placeholder="可能的风险和应对措施" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                {currentProject ? '保存' : '创建'}
              </Button>
              <Button onClick={() => setModalVisible(false)}>取消</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* Detail Modal */}
      <Modal
        title="项目详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={700}
      >
        {currentProject && (
          <div>
            <div style={{ marginBottom: 16 }}>
              <Tag color={statusConfig[currentProject.status].color}>
                {statusConfig[currentProject.status].label}
              </Tag>
              <Text type="secondary">{currentProject.code}</Text>
            </div>
            
            <Title level={4}>{currentProject.name}</Title>
            
            <Progress percent={currentProject.progress} style={{ marginBottom: 16 }} />
            
            <Paragraph>
              <Text strong>目标：</Text>
              <br />
              {currentProject.goal}
            </Paragraph>
            
            {currentProject.background && (
              <Paragraph>
                <Text strong>背景：</Text>
                <br />
                {currentProject.background}
              </Paragraph>
            )}
            
            <Row gutter={16} style={{ marginTop: 16 }}>
              <Col span={8}>
                <Text type="secondary">任务总数</Text>
                <div><Text strong>{currentProject.task_count || 0}</Text></div>
              </Col>
              <Col span={8}>
                <Text type="secondary">已完成</Text>
                <div><Text strong>{currentProject.completed_task_count || 0}</Text></div>
              </Col>
              <Col span={8}>
                <Text type="secondary">总工时</Text>
                <div><Text strong>{currentProject.total_hours || 0}h</Text></div>
              </Col>
            </Row>
          </div>
        )}
      </Modal>
    </div>
  )
}

function ProjectCard({
  project,
  onView,
  onEdit,
  onDelete,
}: {
  project: Project
  onView: (project: Project) => void
  onEdit: (project: Project) => void
  onDelete: (id: string) => void
}) {
  const config = statusConfig[project.status]
  
  return (
    <Card
      className="card-hover"
      actions={[
        <EyeOutlined key="view" onClick={() => onView(project)} />,
        <EditOutlined key="edit" onClick={() => onEdit(project)} />,
        <Popconfirm key="delete" title="确定删除？" onConfirm={() => onDelete(project.id)}>
          <DeleteOutlined />
        </Popconfirm>,
      ]}
    >
      <div style={{ marginBottom: 8 }}>
        <Tag color={config.color}>{config.label}</Tag>
        <Text type="secondary">{project.code}</Text>
      </div>
      
      <Title level={5} style={{ marginBottom: 8 }}>{project.name}</Title>
      
      <Progress percent={project.progress} size="small" style={{ marginBottom: 8 }} />
      
      <Paragraph ellipsis={{ rows: 2 }} type="secondary" style={{ marginBottom: 8 }}>
        {project.goal}
      </Paragraph>
      
      <Space split="·">
        <Text type="secondary">{project.task_count || 0} 任务</Text>
        <Text type="secondary">{project.total_hours || 0}h</Text>
      </Space>
    </Card>
  )
}

