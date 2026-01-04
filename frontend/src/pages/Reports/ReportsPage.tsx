import { useEffect, useState } from 'react'
import {
  Card, Button, Tabs, Typography, Space, Tag, List, Empty, Spin,
  DatePicker, message, Progress
} from 'antd'
import { FileTextOutlined, DownloadOutlined, SyncOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { reportAPI } from '@/services/api'

const { Title, Text, Paragraph } = Typography

interface WeeklyPreview {
  week_number: number
  period_start: string
  period_end: string
  time_distribution: Record<string, { hours: number; percentage: number }>
  completed_by_project: Record<string, Array<{ content: string; output?: string }>>
  in_progress: Array<{ content: string; next_step?: string }>
  blockers: string[]
  suggested_next_plans: string[]
}

export default function ReportsPage() {
  const [loading, setLoading] = useState(false)
  const [weeklyPreview, setWeeklyPreview] = useState<WeeklyPreview | null>(null)
  const [selectedWeek, setSelectedWeek] = useState(dayjs().startOf('week'))

  useEffect(() => {
    loadWeeklyPreview()
  }, [selectedWeek])

  const loadWeeklyPreview = async () => {
    setLoading(true)
    try {
      const data = await reportAPI.previewWeekly(selectedWeek.format('YYYY-MM-DD'))
      setWeeklyPreview(data)
    } catch (error) {
      console.error('Failed to load weekly preview:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateReport = async () => {
    if (!weeklyPreview) return
    
    try {
      await reportAPI.generateReport({
        report_type: 'weekly',
        period_start: weeklyPreview.period_start,
        period_end: weeklyPreview.period_end,
      })
      message.success('周报生成成功')
    } catch (error: any) {
      message.error(error.response?.data?.detail || '生成失败')
    }
  }

  const handleWeekChange = (date: dayjs.Dayjs | null) => {
    if (date) {
      setSelectedWeek(date.startOf('week'))
    }
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 24 }}>
        <Title level={4}>报告中心</Title>
        <Space>
          <DatePicker
            picker="week"
            value={selectedWeek}
            onChange={handleWeekChange}
          />
          <Button
            icon={<SyncOutlined />}
            onClick={loadWeeklyPreview}
            loading={loading}
          >
            刷新
          </Button>
        </Space>
      </div>

      <Tabs
        items={[
          {
            key: 'weekly',
            label: '周报',
            children: (
              <WeeklyReportTab
                preview={weeklyPreview}
                loading={loading}
                onGenerate={handleGenerateReport}
              />
            ),
          },
          {
            key: 'monthly',
            label: '月报',
            children: <ComingSoon />,
          },
          {
            key: 'quarterly',
            label: '季报',
            children: <ComingSoon />,
          },
          {
            key: 'yearly',
            label: '年报',
            children: <ComingSoon />,
          },
        ]}
      />
    </div>
  )
}

function WeeklyReportTab({
  preview,
  loading,
  onGenerate,
}: {
  preview: WeeklyPreview | null
  loading: boolean
  onGenerate: () => void
}) {
  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    )
  }

  if (!preview) {
    return <Empty description="无法加载周报数据" />
  }

  const totalHours = Object.values(preview.time_distribution).reduce(
    (sum, item) => sum + item.hours, 0
  )

  return (
    <div>
      <Card style={{ marginBottom: 16 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <Title level={5} style={{ marginBottom: 4 }}>
              第{preview.week_number}周 周报
            </Title>
            <Text type="secondary">
              {dayjs(preview.period_start).format('MM.DD')} - {dayjs(preview.period_end).format('MM.DD')}
            </Text>
          </div>
          <Space>
            <Button icon={<DownloadOutlined />}>导出PDF</Button>
            <Button type="primary" icon={<FileTextOutlined />} onClick={onGenerate}>
              生成周报
            </Button>
          </Space>
        </div>
      </Card>

      {/* Time Distribution */}
      <Card title="📈 本周工时分布" style={{ marginBottom: 16 }}>
        <div style={{ marginBottom: 8 }}>
          <Text strong>总计：{totalHours.toFixed(1)}h</Text>
        </div>
        {Object.entries(preview.time_distribution).map(([name, data]) => (
          <div key={name} style={{ marginBottom: 8 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
              <Text>{name}</Text>
              <Text>{data.hours.toFixed(1)}h ({data.percentage}%)</Text>
            </div>
            <Progress percent={data.percentage} showInfo={false} />
          </div>
        ))}
      </Card>

      {/* Completed */}
      <Card title="✅ 本周产出" style={{ marginBottom: 16 }}>
        {Object.keys(preview.completed_by_project).length === 0 ? (
          <Empty description="本周暂无完成项" image={Empty.PRESENTED_IMAGE_SIMPLE} />
        ) : (
          Object.entries(preview.completed_by_project).map(([project, items]) => (
            <div key={project} style={{ marginBottom: 16 }}>
              <Text strong>【{project}】</Text>
              <List
                size="small"
                dataSource={items}
                renderItem={(item) => (
                  <List.Item>
                    <Space direction="vertical" size={0}>
                      <Text>• {item.content}</Text>
                      {item.output && <Text type="secondary">→ {item.output}</Text>}
                    </Space>
                  </List.Item>
                )}
              />
            </div>
          ))
        )}
      </Card>

      {/* In Progress */}
      <Card title="🔄 推进中的工作" style={{ marginBottom: 16 }}>
        {preview.in_progress.length === 0 ? (
          <Empty description="暂无进行中的工作" image={Empty.PRESENTED_IMAGE_SIMPLE} />
        ) : (
          <List
            size="small"
            dataSource={preview.in_progress}
            renderItem={(item) => (
              <List.Item>
                <Space direction="vertical" size={0}>
                  <Text>• {item.content}</Text>
                  {item.next_step && <Text type="secondary">下一步: {item.next_step}</Text>}
                </Space>
              </List.Item>
            )}
          />
        )}
      </Card>

      {/* Blockers */}
      {preview.blockers.length > 0 && (
        <Card title="⚠️ 风险与阻塞" style={{ marginBottom: 16 }}>
          <List
            size="small"
            dataSource={preview.blockers}
            renderItem={(item) => (
              <List.Item>
                <Text type="danger">• {item}</Text>
              </List.Item>
            )}
          />
        </Card>
      )}

      {/* Suggested Next Plans */}
      <Card title="📋 下周计划建议">
        {preview.suggested_next_plans.length === 0 ? (
          <Text type="secondary">请手动添加下周计划</Text>
        ) : (
          <List
            size="small"
            dataSource={preview.suggested_next_plans}
            renderItem={(item, index) => (
              <List.Item>
                <Text>{index + 1}. {item}</Text>
              </List.Item>
            )}
          />
        )}
      </Card>
    </div>
  )
}

function ComingSoon() {
  return (
    <Card>
      <Empty
        description={
          <Space direction="vertical">
            <Text>功能开发中</Text>
            <Text type="secondary">月报、季报、年报将从周报自动汇总生成</Text>
          </Space>
        }
      />
    </Card>
  )
}

