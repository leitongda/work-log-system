import { useEffect, useState } from 'react'
import {
  Card, Button, Modal, Form, Input, Select, Space, Tag, Typography,
  message, Popconfirm, List, Empty, Row, Col
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined, EyeOutlined, SearchOutlined } from '@ant-design/icons'
import { knowledgeAPI } from '@/services/api'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input

type KnowledgeCategory = 'decision' | 'method' | 'solution' | 'template' | 'material'

interface Knowledge {
  id: string
  topic: string
  decision: string
  rationale?: string
  alternatives?: string
  impact?: string
  category: KnowledgeCategory
  tags?: string[]
  participants?: string[]
  project_name?: string
  author_name?: string
  view_count: number
  created_at: string
}

const categoryConfig: Record<KnowledgeCategory, { color: string; label: string }> = {
  decision: { color: 'purple', label: '决策记录' },
  method: { color: 'blue', label: '最佳实践' },
  solution: { color: 'green', label: '问题方案' },
  template: { color: 'orange', label: '文档模板' },
  material: { color: 'cyan', label: '复用材料' },
}

export default function KnowledgePage() {
  const [loading, setLoading] = useState(false)
  const [items, setItems] = useState<Knowledge[]>([])
  const [modalVisible, setModalVisible] = useState(false)
  const [detailVisible, setDetailVisible] = useState(false)
  const [currentItem, setCurrentItem] = useState<Knowledge | null>(null)
  const [form] = Form.useForm()
  const [categoryFilter, setCategoryFilter] = useState<KnowledgeCategory | undefined>()
  const [searchText, setSearchText] = useState('')

  useEffect(() => {
    loadData()
  }, [categoryFilter, searchText])

  const loadData = async () => {
    setLoading(true)
    try {
      const data = await knowledgeAPI.getKnowledgeList({
        category: categoryFilter,
        search: searchText || undefined,
      })
      setItems(data.items)
    } catch (error) {
      console.error('Failed to load knowledge:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleCreate = () => {
    setCurrentItem(null)
    form.resetFields()
    setModalVisible(true)
  }

  const handleEdit = (item: Knowledge) => {
    setCurrentItem(item)
    form.setFieldsValue({
      topic: item.topic,
      decision: item.decision,
      rationale: item.rationale,
      alternatives: item.alternatives,
      impact: item.impact,
      category: item.category,
      tags: item.tags,
    })
    setModalVisible(true)
  }

  const handleView = async (item: Knowledge) => {
    try {
      const detail = await knowledgeAPI.getKnowledge(item.id)
      setCurrentItem(detail)
      setDetailVisible(true)
    } catch {
      message.error('获取详情失败')
    }
  }

  const handleDelete = async (id: string) => {
    try {
      await knowledgeAPI.deleteKnowledge(id)
      message.success('删除成功')
      loadData()
    } catch {
      message.error('删除失败')
    }
  }

  const handleSubmit = async (values: any) => {
    try {
      if (currentItem) {
        await knowledgeAPI.updateKnowledge(currentItem.id, values)
        message.success('更新成功')
      } else {
        await knowledgeAPI.createKnowledge(values)
        message.success('创建成功')
      }
      setModalVisible(false)
      form.resetFields()
      loadData()
    } catch {
      message.error('操作失败')
    }
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 24 }}>
        <Title level={4}>知识库</Title>
        <Space>
          <Input
            placeholder="搜索..."
            prefix={<SearchOutlined />}
            style={{ width: 200 }}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            allowClear
          />
          <Select
            placeholder="分类筛选"
            allowClear
            style={{ width: 140 }}
            value={categoryFilter}
            onChange={setCategoryFilter}
          >
            {Object.entries(categoryConfig).map(([key, config]) => (
              <Select.Option key={key} value={key}>
                <Tag color={config.color}>{config.label}</Tag>
              </Select.Option>
            ))}
          </Select>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
            新建知识
          </Button>
        </Space>
      </div>

      {items.length === 0 ? (
        <Empty description="暂无知识条目" />
      ) : (
        <Row gutter={[16, 16]}>
          {items.map((item) => (
            <Col key={item.id} xs={24} sm={12} lg={8}>
              <KnowledgeCard
                item={item}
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
        title={currentItem ? '编辑知识' : '新建知识'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
        width={700}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{ category: 'decision' }}
        >
          <Form.Item
            name="topic"
            label="主题"
            rules={[{ required: true, message: '请输入主题' }]}
          >
            <Input placeholder="知识/决策的主题" />
          </Form.Item>

          <Form.Item
            name="category"
            label="分类"
            rules={[{ required: true }]}
          >
            <Select>
              {Object.entries(categoryConfig).map(([key, config]) => (
                <Select.Option key={key} value={key}>
                  <Tag color={config.color}>{config.label}</Tag>
                </Select.Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="decision"
            label="结论"
            rules={[{ required: true, message: '请输入结论' }]}
            extra="决策必须能回溯到'为什么这么定'"
          >
            <TextArea rows={3} placeholder="核心结论或内容" />
          </Form.Item>

          <Form.Item name="rationale" label="原因">
            <TextArea rows={2} placeholder="为什么做出这个决定？" />
          </Form.Item>

          <Form.Item name="alternatives" label="备选方案">
            <TextArea rows={2} placeholder="考虑过哪些其他方案？" />
          </Form.Item>

          <Form.Item name="impact" label="影响范围">
            <Input placeholder="这个决定会影响什么？" />
          </Form.Item>

          <Form.Item name="tags" label="标签">
            <Select mode="tags" placeholder="添加标签" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                {currentItem ? '保存' : '创建'}
              </Button>
              <Button onClick={() => setModalVisible(false)}>取消</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* Detail Modal */}
      <Modal
        title="知识详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={700}
      >
        {currentItem && (
          <div>
            <Space style={{ marginBottom: 16 }}>
              <Tag color={categoryConfig[currentItem.category].color}>
                {categoryConfig[currentItem.category].label}
              </Tag>
              <Text type="secondary">浏览 {currentItem.view_count} 次</Text>
            </Space>

            <Title level={4}>{currentItem.topic}</Title>

            <Paragraph>
              <Text strong>结论：</Text>
              <br />
              {currentItem.decision}
            </Paragraph>

            {currentItem.rationale && (
              <Paragraph>
                <Text strong>原因：</Text>
                <br />
                {currentItem.rationale}
              </Paragraph>
            )}

            {currentItem.alternatives && (
              <Paragraph>
                <Text strong>备选方案：</Text>
                <br />
                {currentItem.alternatives}
              </Paragraph>
            )}

            {currentItem.impact && (
              <Paragraph>
                <Text strong>影响范围：</Text>
                <br />
                {currentItem.impact}
              </Paragraph>
            )}

            {currentItem.tags && currentItem.tags.length > 0 && (
              <Space wrap style={{ marginTop: 16 }}>
                {currentItem.tags.map((tag) => (
                  <Tag key={tag}>{tag}</Tag>
                ))}
              </Space>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}

function KnowledgeCard({
  item,
  onView,
  onEdit,
  onDelete,
}: {
  item: Knowledge
  onView: (item: Knowledge) => void
  onEdit: (item: Knowledge) => void
  onDelete: (id: string) => void
}) {
  const config = categoryConfig[item.category]

  return (
    <Card
      className="card-hover"
      actions={[
        <EyeOutlined key="view" onClick={() => onView(item)} />,
        <EditOutlined key="edit" onClick={() => onEdit(item)} />,
        <Popconfirm key="delete" title="确定删除？" onConfirm={() => onDelete(item.id)}>
          <DeleteOutlined />
        </Popconfirm>,
      ]}
    >
      <div style={{ marginBottom: 8 }}>
        <Tag color={config.color}>{config.label}</Tag>
      </div>

      <Title level={5} style={{ marginBottom: 8 }}>{item.topic}</Title>

      <Paragraph ellipsis={{ rows: 2 }} type="secondary">
        {item.decision}
      </Paragraph>

      <Space split="·">
        <Text type="secondary">{item.author_name}</Text>
        <Text type="secondary">{item.view_count} 浏览</Text>
      </Space>
    </Card>
  )
}

