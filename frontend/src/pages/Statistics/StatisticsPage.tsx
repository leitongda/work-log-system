import { useEffect, useState } from 'react'
import { Card, Row, Col, DatePicker, Typography, Statistic, Spin } from 'antd'
import {
  ClockCircleOutlined, CheckCircleOutlined, ExclamationCircleOutlined,
  RiseOutlined, TrophyOutlined
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import dayjs from 'dayjs'
import { statisticsAPI } from '@/services/api'

const { Title, Text } = Typography
const { RangePicker } = DatePicker

interface TimeDistribution {
  by_project: Record<string, number>
  by_tag: Record<string, number>
  by_status: { done: number; in_progress: number; blocked: number }
  total_hours: number
}

interface EfficiencyMetrics {
  total_logs: number
  total_hours: number
  avg_hours_per_day: number
  blocked_count: number
  blocked_days: number
  completion_rate: number
  most_productive_day: string | null
}

export default function StatisticsPage() {
  const [loading, setLoading] = useState(true)
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs]>([
    dayjs().subtract(30, 'day'),
    dayjs(),
  ])
  const [timeDistribution, setTimeDistribution] = useState<TimeDistribution | null>(null)
  const [efficiency, setEfficiency] = useState<EfficiencyMetrics | null>(null)

  useEffect(() => {
    loadData()
  }, [dateRange])

  const loadData = async () => {
    setLoading(true)
    try {
      const params = {
        start_date: dateRange[0].format('YYYY-MM-DD'),
        end_date: dateRange[1].format('YYYY-MM-DD'),
      }
      const [timeData, effData] = await Promise.all([
        statisticsAPI.getTimeDistribution(params),
        statisticsAPI.getEfficiency(params),
      ])
      setTimeDistribution(timeData)
      setEfficiency(effData)
    } catch (error) {
      console.error('Failed to load statistics:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleDateChange = (dates: any) => {
    if (dates && dates[0] && dates[1]) {
      setDateRange([dates[0], dates[1]])
    }
  }

  const getProjectPieOption = () => {
    if (!timeDistribution) return {}
    
    const data = Object.entries(timeDistribution.by_project)
      .filter(([_, value]) => value > 0)
      .map(([name, value]) => ({ name, value: Number(value.toFixed(1)) }))
      .sort((a, b) => b.value - a.value)

    return {
      tooltip: {
        trigger: 'item',
        formatter: '{b}: {c}h ({d}%)',
      },
      legend: {
        orient: 'vertical',
        right: 10,
        top: 'center',
      },
      series: [
        {
          type: 'pie',
          radius: ['40%', '70%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 10,
            borderColor: '#fff',
            borderWidth: 2,
          },
          label: {
            show: false,
          },
          data,
        },
      ],
    }
  }

  const getTagBarOption = () => {
    if (!timeDistribution) return {}

    const sortedData = Object.entries(timeDistribution.by_tag)
      .filter(([_, value]) => value > 0)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)

    return {
      tooltip: {
        trigger: 'axis',
        formatter: '{b}: {c}h',
      },
      xAxis: {
        type: 'category',
        data: sortedData.map(([name]) => name),
        axisLabel: {
          rotate: 45,
        },
      },
      yAxis: {
        type: 'value',
        name: '小时',
      },
      series: [
        {
          type: 'bar',
          data: sortedData.map(([_, value]) => Number(value.toFixed(1))),
          itemStyle: {
            color: '#1677ff',
          },
        },
      ],
    }
  }

  const getStatusPieOption = () => {
    if (!timeDistribution) return {}

    return {
      tooltip: {
        trigger: 'item',
        formatter: '{b}: {c}h ({d}%)',
      },
      series: [
        {
          type: 'pie',
          radius: '70%',
          data: [
            { name: '已完成', value: timeDistribution.by_status.done, itemStyle: { color: '#52c41a' } },
            { name: '进行中', value: timeDistribution.by_status.in_progress, itemStyle: { color: '#1677ff' } },
            { name: '已阻塞', value: timeDistribution.by_status.blocked, itemStyle: { color: '#ff4d4f' } },
          ].filter(item => item.value > 0),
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
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 24 }}>
        <Title level={4}>统计分析</Title>
        <RangePicker
          value={dateRange}
          onChange={handleDateChange}
        />
      </div>

      {/* Summary Cards */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="总工时"
              value={efficiency?.total_hours || 0}
              suffix="小时"
              prefix={<ClockCircleOutlined style={{ color: '#1677ff' }} />}
              precision={1}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="日均工时"
              value={efficiency?.avg_hours_per_day || 0}
              suffix="小时/天"
              prefix={<RiseOutlined style={{ color: '#52c41a' }} />}
              precision={1}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="完成率"
              value={efficiency?.completion_rate || 0}
              suffix="%"
              prefix={<CheckCircleOutlined style={{ color: '#52c41a' }} />}
              precision={1}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="阻塞天数"
              value={efficiency?.blocked_days || 0}
              suffix="天"
              prefix={<ExclamationCircleOutlined style={{ color: '#ff4d4f' }} />}
            />
          </Card>
        </Col>
      </Row>

      {/* Most Productive Day */}
      {efficiency?.most_productive_day && (
        <Card style={{ marginBottom: 24 }}>
          <Space>
            <TrophyOutlined style={{ color: '#faad14', fontSize: 24 }} />
            <Text>
              最高效的日子是 <Text strong>{efficiency.most_productive_day}</Text>
            </Text>
          </Space>
        </Card>
      )}

      {/* Charts */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="项目工时分布">
            <ReactECharts option={getProjectPieOption()} style={{ height: 300 }} />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="工作类型分布">
            <ReactECharts option={getTagBarOption()} style={{ height: 300 }} />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="状态分布">
            <ReactECharts option={getStatusPieOption()} style={{ height: 300 }} />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="效率分析">
            <div style={{ padding: 20 }}>
              <Row gutter={16}>
                <Col span={12}>
                  <Statistic title="记录总数" value={efficiency?.total_logs || 0} />
                </Col>
                <Col span={12}>
                  <Statistic title="阻塞次数" value={efficiency?.blocked_count || 0} />
                </Col>
              </Row>
              <div style={{ marginTop: 24 }}>
                <Text type="secondary">
                  复盘建议：关注阻塞原因，优化工作流程，提高完成率
                </Text>
              </div>
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  )
}

