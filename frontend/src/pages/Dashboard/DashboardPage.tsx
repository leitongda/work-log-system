import { useEffect, useState } from 'react'
import { Row, Col, Card, Statistic, Typography, Spin } from 'antd'
import {
  ClockCircleOutlined,
  CheckCircleOutlined,
  SyncOutlined,
  ExclamationCircleOutlined,
  ProjectOutlined,
  UnorderedListOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { statisticsAPI } from '@/services/api'

const { Title, Text } = Typography

interface DashboardStats {
  today_hours: number
  today_done: number
  today_in_progress: number
  today_blocked: number
  week_hours: number
  week_done: number
  active_projects: number
  pending_tasks: number
}

interface WeeklyComparison {
  current_week: {
    total_hours: number
    done_count: number
    blocked_count: number
  }
  previous_week: {
    total_hours: number
    done_count: number
  }
  change_percentage: number
}

export default function DashboardPage() {
  const [loading, setLoading] = useState(true)
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [weeklyComparison, setWeeklyComparison] = useState<WeeklyComparison | null>(null)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [dashboardData, weeklyData] = await Promise.all([
        statisticsAPI.getDashboard(),
        statisticsAPI.getWeeklyComparison(),
      ])
      setStats(dashboardData)
      setWeeklyComparison(weeklyData)
    } catch (error) {
      console.error('Failed to load dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }

  const getWeeklyChartOption = () => {
    if (!weeklyComparison) return {}
    
    return {
      tooltip: {
        trigger: 'axis',
      },
      legend: {
        data: ['本周', '上周'],
      },
      xAxis: {
        type: 'category',
        data: ['工时', '完成数'],
      },
      yAxis: {
        type: 'value',
      },
      series: [
        {
          name: '本周',
          type: 'bar',
          data: [weeklyComparison.current_week.total_hours, weeklyComparison.current_week.done_count],
          itemStyle: { color: '#1677ff' },
        },
        {
          name: '上周',
          type: 'bar',
          data: [weeklyComparison.previous_week.total_hours, weeklyComparison.previous_week.done_count],
          itemStyle: { color: '#91caff' },
        },
      ],
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 100 }}>
        <Spin size="large" />
      </div>
    )
  }

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>工作台</Title>
      
      {/* Today's Stats */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="今日工时"
              value={stats?.today_hours || 0}
              suffix="小时"
              prefix={<ClockCircleOutlined style={{ color: '#1677ff' }} />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="今日完成"
              value={stats?.today_done || 0}
              prefix={<CheckCircleOutlined style={{ color: '#52c41a' }} />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="进行中"
              value={stats?.today_in_progress || 0}
              prefix={<SyncOutlined style={{ color: '#1677ff' }} />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="已阻塞"
              value={stats?.today_blocked || 0}
              prefix={<ExclamationCircleOutlined style={{ color: '#ff4d4f' }} />}
            />
          </Card>
        </Col>
      </Row>

      {/* Week Stats */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="本周累计工时"
              value={stats?.week_hours || 0}
              suffix="小时"
              valueStyle={{ color: '#1677ff' }}
            />
            {weeklyComparison && (
              <Text type={weeklyComparison.change_percentage >= 0 ? 'success' : 'danger'}>
                较上周 {weeklyComparison.change_percentage >= 0 ? '+' : ''}{weeklyComparison.change_percentage.toFixed(1)}%
              </Text>
            )}
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="本周完成"
              value={stats?.week_done || 0}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="活跃项目"
              value={stats?.active_projects || 0}
              prefix={<ProjectOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="待处理任务"
              value={stats?.pending_tasks || 0}
              prefix={<UnorderedListOutlined />}
            />
          </Card>
        </Col>
      </Row>

      {/* Charts */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="周对比">
            <ReactECharts option={getWeeklyChartOption()} style={{ height: 300 }} />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="快捷操作">
            <div style={{ padding: 20, textAlign: 'center' }}>
              <Text type="secondary">
                点击左侧菜单开始记录今日工作
              </Text>
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  )
}

