import { useState, useEffect } from 'react'
import {
  Card,
  Button,
  Input,
  Select,
  Space,
  Typography,
  Row,
  Col,
  Spin,
  Divider,
  Tag,
  Tabs,
  Modal,
  Slider,
  Image,
  Tooltip,
  Progress,
  Empty,
  Radio,
  Checkbox,
  List,
  Avatar,
  Popover,
  Alert,
  Steps,
  theme,
} from 'antd'
import {
  PictureOutlined,
  ThunderboltOutlined,
  DownloadOutlined,
  ReloadOutlined,
  SwapOutlined,
  DeleteOutlined,
  HistoryOutlined,
  AppstoreOutlined,
  FileImageOutlined,
  SearchOutlined,
  CopyOutlined,
  EyeOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  ExclamationCircleOutlined,
  TagsOutlined,
} from '@ant-design/icons'
import {
  imageGenApi,
  imageApi,
  productApi,
  type ImageSuiteQualityMessage,
  type ImageSuiteResult,
  type ImageSuiteTraceEvent,
} from '../services/api'
import { formatFileSize, formatTime } from '../utils/format'
import { getHolderMessage } from '../utils/antdHolder'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input
const { Option } = Select
const { useToken } = theme

// Types
interface GeneratedImage {
  id: string
  url: string
  type: string
  style: string
  timestamp: number
  status: 'generating' | 'done' | 'failed'
  progress?: number
  width?: number
  height?: number
  fileSize?: number
  skuId?: number
  productName?: string
  prompt?: string
  error?: string
}

interface Template {
  id: string
  name: string
  type: string
  category?: string
  config: Record<string, any>
  preview_url?: string
  is_builtin: boolean
}

interface Product {
  id: number
  name: string
  skus?: { id: number; name: string }[]
}

type SuiteModuleKey = 'main' | 'scene' | 'info' | 'size' | 'a_plus'

interface SuiteModule {
  key: SuiteModuleKey
  title: string
  subtitle: string
  size: string
  prompt: string
}

interface SuiteRunRecord {
  id: string
  timestamp: number
  productName: string
  marketplace: string
  requestedTypes: string[]
  status: ImageSuiteResult['status'] | 'request_failed'
  result?: ImageSuiteResult
  error?: string
}

type SuiteExecution =
  | {
      phase: 'running'
      timestamp: number
      productName: string
      requestedTypes: string[]
    }
  | {
      phase: 'finished'
      run: SuiteRunRecord
    }

const marketplaceOptions = [
  { value: 'amazon_us', label: 'Amazon US' },
  { value: 'amazon_eu', label: 'Amazon EU' },
  { value: 'amazon_jp', label: 'Amazon JP' },
  { value: 'shopify', label: 'Shopify' },
]

const suiteModules: SuiteModule[] = [
  {
    key: 'main',
    title: '白底主图',
    subtitle: '产品居中，占画面 85%',
    size: '2000 x 2000',
    prompt: 'pure white background, centered product, product occupies 85% of frame, studio lighting, no text, no watermark',
  },
  {
    key: 'scene',
    title: '生活场景',
    subtitle: '真实使用空间和氛围',
    size: '1500 x 1000',
    prompt: 'lifestyle product photography in a realistic home setting, natural light, product in use, premium ecommerce style',
  },
  {
    key: 'info',
    title: '卖点信息图',
    subtitle: '图标化呈现核心卖点',
    size: '1200 x 1200',
    prompt: 'clean ecommerce infographic with feature callouts, simple icons, readable layout, white background',
  },
  {
    key: 'size',
    title: '尺寸规格图',
    subtitle: '规格、比例、使用边界',
    size: '1200 x 1200',
    prompt: 'technical size chart with dimension arrows, scale reference, clean product specification layout',
  },
  {
    key: 'a_plus',
    title: 'A+ 横幅',
    subtitle: '品牌感和场景氛围',
    size: '970 x 600',
    prompt: 'Amazon A+ content banner, premium brand visual, product benefits, editorial ecommerce composition',
  },
]

const SUITE_RUN_HISTORY_KEY = 'image_suite_run_history'
const SUITE_RUN_HISTORY_LIMIT = 20

const Images = () => {
  const { token } = useToken()

  // Core state
  const [prompt, setPrompt] = useState('')
  const [negativePrompt, setNegativePrompt] = useState('blurry, low quality, text, watermark')
  const [imageType, setImageType] = useState('main')
  const [style, setStyle] = useState('modern')
  const [loading, setLoading] = useState(false)
  const [generatedImages, setGeneratedImages] = useState<GeneratedImage[]>([])
  const [selectedImages, setSelectedImages] = useState<string[]>([])

  // Template state
  const [templates, setTemplates] = useState<Template[]>([])
  const [templateLoading, setTemplateLoading] = useState(false)
  const [templateFilter, setTemplateFilter] = useState<string>('all')

  // History state
  const [history, setHistory] = useState<GeneratedImage[]>([])

  // Preview modal state
  const [previewVisible, setPreviewVisible] = useState(false)
  const [previewImage, setPreviewImage] = useState<GeneratedImage | null>(null)
  const [compareMode, setCompareMode] = useState(false)
  const [compareImage, setCompareImage] = useState<GeneratedImage | null>(null)

  // Product/SKU selector state
  const [products, setProducts] = useState<Product[]>([])
  const [selectedProduct, setSelectedProduct] = useState<number | null>(null)
  const [selectedSku, setSelectedSku] = useState<number | null>(null)
  const [productLoading, setProductLoading] = useState(false)

  // Product suite generation state
  const [batchMode, setBatchMode] = useState(true)
  const [batchTypes, setBatchTypes] = useState<string[]>(['main', 'scene', 'info', 'size'])
  const [marketplace, setMarketplace] = useState('amazon_us')
  const [productBrief, setProductBrief] = useState('')
  const [suiteCollapsed, setSuiteCollapsed] = useState(false)
  const [suiteExecution, setSuiteExecution] = useState<SuiteExecution | null>(null)
  const [suiteRunHistory, setSuiteRunHistory] = useState<SuiteRunRecord[]>([])
  const [selectedSuiteRun, setSelectedSuiteRun] = useState<SuiteRunRecord | null>(null)
  const [moduleCounts, setModuleCounts] = useState<Record<SuiteModuleKey, number>>({
    main: 1,
    scene: 2,
    info: 1,
    size: 1,
    a_plus: 1,
  })



  // Generation dimensions
  const [width, setWidth] = useState(1024)
  const [height, setHeight] = useState(1024)
  const [numImages, setNumImages] = useState(1)

  // Prompt templates
  const promptTemplates: Record<string, { label: string; templates: { name: string; prompt: string }[] }> = {
    main: {
      label: '主图模板',
      templates: [
        {
          name: '标准白底主图',
          prompt: 'Professional Amazon product photography, {product}, pure white background, studio lighting, high resolution, product centered, clean and minimal, 4K quality',
        },
        {
          name: '高端质感主图',
          prompt: 'Premium product photography, {product}, white background, soft shadows, luxury feel, high-end e-commerce style, professional lighting setup',
        },
        {
          name: '3D渲染主图',
          prompt: '3D render of {product}, white background, product visualization, clean design, studio lighting, photorealistic rendering',
        },
      ],
    },
    scene: {
      label: '场景图模板',
      templates: [
        {
          name: '现代家居场景',
          prompt: 'Lifestyle product photography, {product} in a modern home setting, natural lighting, cozy atmosphere, home decor style',
        },
        {
          name: '户外使用场景',
          prompt: 'Outdoor lifestyle photography, {product} being used outdoors, natural environment, adventure style, vibrant colors',
        },
        {
          name: '办公室场景',
          prompt: 'Office setting product photography, {product} on a modern desk, professional workspace, clean and organized',
        },
      ],
    },
    info: {
      label: '信息图模板',
      templates: [
        {
          name: '卖点展示图',
          prompt: 'Product infographic design, {product}, highlighting key features, icons and text layout, white background, professional e-commerce style',
        },
        {
          name: '尺寸对比图',
          prompt: 'Size comparison infographic, {product}, showing dimensions, ruler for scale, clean technical illustration',
        },
        {
          name: '材质细节图',
          prompt: 'Material detail close-up photography, {product}, showing texture and quality, macro photography style, sharp focus',
        },
      ],
    },
    size: {
      label: '尺寸图模板',
      templates: [
        {
          name: '标准尺寸图',
          prompt: 'Product size chart infographic, {product}, showing all dimensions with arrows and measurements, clean white background, technical illustration style',
        },
      ],
    },
  }

  // Dimension presets
  const dimensionPresets = [
    { label: 'Amazon 主图 (2000x2000)', w: 2000, h: 2000 },
    { label: '正方形 (1024x1024)', w: 1024, h: 1024 },
    { label: '横版 (1500x1000)', w: 1500, h: 1000 },
    { label: '竖版 (1000x1500)', w: 1000, h: 1500 },
    { label: 'A+ 横幅 (970x600)', w: 970, h: 600 },
  ]

  // Load templates on mount
  useEffect(() => {
    loadTemplates()
    loadProducts()
    // Load history from localStorage
    const savedHistory = localStorage.getItem('image_gen_history')
    if (savedHistory) {
      try {
        setHistory(JSON.parse(savedHistory))
      } catch (error) {
        console.warn('Invalid image history cache:', error)
      }
    }
    const savedSuiteRuns = localStorage.getItem(SUITE_RUN_HISTORY_KEY)
    if (savedSuiteRuns) {
      try {
        setSuiteRunHistory(JSON.parse(savedSuiteRuns))
      } catch (error) {
        console.warn('Invalid image suite history cache:', error)
      }
    }
  }, [])

  const loadTemplates = async () => {
    setTemplateLoading(true)
    try {
      const result = await imageApi.getTemplates()
      if ((result as any).code === 200 && result.data) {
        setTemplates(result.data)
      }
    } catch {
      // Use built-in templates if API fails
    } finally {
      setTemplateLoading(false)
    }
  }

  const loadProducts = async () => {
    setProductLoading(true)
    try {
      const result = await productApi.getList() as any
      if (result.code === 200 && result.data) {
        const items = Array.isArray(result.data) ? result.data : result.data.items || []
        setProducts(items.map((p: any) => ({
          id: p.id,
          name: p.name || p.title_cn || p.title_en || `商品#${p.id}`,
          skus: p.skus,
        })))
      }
    } catch {
      // Silently fail - product selector is optional
    } finally {
      setProductLoading(false)
    }
  }

  const saveToHistory = (images: GeneratedImage[]) => {
    setHistory(previous => {
      const newHistory = [...images, ...previous].slice(0, 100)
      try {
        localStorage.setItem('image_gen_history', JSON.stringify(newHistory))
      } catch (error) {
        console.warn('Unable to persist image history:', error)
      }
      return newHistory
    })
  }

  const saveSuiteRun = (run: SuiteRunRecord) => {
    setSuiteRunHistory(previous => {
      const newHistory = [run, ...previous.filter(item => item.id !== run.id)]
        .slice(0, SUITE_RUN_HISTORY_LIMIT)
      try {
        localStorage.setItem(SUITE_RUN_HISTORY_KEY, JSON.stringify(newHistory))
      } catch (error) {
        console.warn('Unable to persist image suite history:', error)
      }
      return newHistory
    })
  }

  const selectedProductName = products.find(p => p.id === selectedProduct)?.name || ''

  const selectedMarketplace = marketplaceOptions.find(item => item.value === marketplace) || marketplaceOptions[0]

  const selectedSuiteModules = suiteModules.filter(module => batchTypes.includes(module.key))

  const totalSuiteImages = selectedSuiteModules.reduce(
    (sum, module) => sum + moduleCounts[module.key],
    0
  )

  const updateModuleCount = (moduleKey: SuiteModuleKey, value: number) => {
    const nextValue = Math.min(4, Math.max(1, Number.isFinite(value) ? value : 1))
    setModuleCounts(prev => ({ ...prev, [moduleKey]: nextValue }))
  }

  const startGeneration = (types: string[]) => {
    const timestamp = Date.now()
    const placeholders: GeneratedImage[] = types.map((type, index) => ({
      id: `gen_${timestamp}_${index}`,
      url: '',
      type,
      style,
      timestamp,
      status: 'generating',
      progress: 0,
      skuId: selectedSku || undefined,
      productName: selectedProductName || productBrief.trim() || undefined,
    }))

    setGeneratedImages(prev => [...placeholders, ...prev])
    return placeholders.map(image => image.id)
  }

  const finishGeneration = (placeholderIds: string[], images: GeneratedImage[]) => {
    const placeholderIdSet = new Set(placeholderIds)
    setGeneratedImages(prev => [
      ...images,
      ...prev.filter(image => !placeholderIdSet.has(image.id)),
    ])

    const completedImages = images.filter(image => image.status === 'done')
    if (completedImages.length > 0) {
      saveToHistory(completedImages)
    }
  }

  const getGenerationErrorMessage = (error: unknown) => {
    const parsedMessage = (error as { parsedError?: { message?: string } })?.parsedError?.message
    return parsedMessage || (error instanceof Error ? error.message : '图片生成失败，请重试')
  }

  const handleGenerateSuite = async () => {
    if (selectedSuiteModules.length === 0) {
      getHolderMessage().warning('请选择至少一个套图模块')
      return
    }

    if (!prompt.trim() && !productBrief.trim() && !selectedProductName) {
      getHolderMessage().warning('请填写产品信息或选择关联商品')
      return
    }

    const startedAt = Date.now()
    const runProductName = selectedProductName || productBrief.trim() || 'ecommerce product'
    const requestedTypes = selectedSuiteModules.map(module => module.key)
    const suiteRequest = {
      product_name: runProductName,
      product_type: 'ecommerce product',
      image_types: requestedTypes,
      counts: Object.fromEntries(selectedSuiteModules.map(module => [module.key, moduleCounts[module.key]])),
      style,
      marketplace,
      product_brief: productBrief.trim() || prompt.trim(),
      negative_prompt: negativePrompt,
      max_retries: 1,
    }
    const placeholderTypes = selectedSuiteModules.flatMap(module =>
      Array.from({ length: moduleCounts[module.key] }, () => module.key)
    )
    const placeholderIds = startGeneration(placeholderTypes)
    setSuiteExecution({
      phase: 'running',
      timestamp: startedAt,
      productName: runProductName,
      requestedTypes,
    })
    setLoading(true)

    try {
      const result = await imageGenApi.generateSuite(suiteRequest)
      const timestamp = Date.now()
      const moduleEntries = Object.entries(result.data.images)
      const newImages = moduleEntries.flatMap(([type, item]) => {
        const paths = item.images.length > 0
          ? item.images
          : item.image_path
            ? [item.image_path]
            : []

        if (paths.length === 0) {
          return [{
            id: `gen_${timestamp}_${type}_failed`,
            url: '',
            type,
            style,
            timestamp,
            status: 'failed' as const,
            width: item.width,
            height: item.height,
            skuId: selectedSku || undefined,
            productName: selectedProductName || productBrief.trim() || undefined,
            prompt: item.prompt,
            error: item.error || '该模块未返回可用图片',
          }]
        }

        return paths.map((path, index): GeneratedImage => ({
          id: `gen_${timestamp}_${type}_${index}`,
          url: `/api/v1/static/images/file/${path}`,
          type,
          style,
          timestamp,
          status: item.status === 'success' ? 'done' : 'failed',
          width: item.width,
          height: item.height,
          skuId: selectedSku || undefined,
          productName: selectedProductName || productBrief.trim() || undefined,
          prompt: item.prompt,
          error: item.error,
        }))
      })

      const completedImages = newImages.filter(image => image.status === 'done')
      const failedModules = moduleEntries.filter(([, item]) => item.status === 'failed')
      const qualityIssues = result.data.quality.issues
      const qualityWarnings = result.data.quality.warnings
      const run: SuiteRunRecord = {
        id: `suite_${startedAt}`,
        timestamp: startedAt,
        productName: runProductName,
        marketplace,
        requestedTypes,
        status: result.data.status,
        result: result.data,
      }

      finishGeneration(placeholderIds, newImages)
      setSuiteExecution({ phase: 'finished', run })
      saveSuiteRun(run)

      if (result.data.status === 'failed' || completedImages.length === 0) {
        const detail = failedModules[0]?.[1].error || qualityIssues[0]?.message || result.data.error
        getHolderMessage().error(detail ? `套图生成失败：${detail}` : '套图生成失败')
        return
      }

      const notices: string[] = []
      if (failedModules.length > 0) {
        notices.push(`${failedModules.length} 个模块失败`)
      }
      if (qualityIssues.length > 0) {
        notices.push(`质检发现 ${qualityIssues.length} 个问题：${qualityIssues[0].message}`)
      }
      if (qualityWarnings.length > 0) {
        notices.push(`质检有 ${qualityWarnings.length} 条提醒`)
      }

      const completionMessage = `套图生成 ${completedImages.length} 张${notices.length > 0 ? `；${notices.join('；')}` : ''}`
      if (result.data.status === 'partial' || notices.length > 0) {
        getHolderMessage().warning(completionMessage)
      } else {
        getHolderMessage().success(completionMessage)
      }
    } catch (error: unknown) {
      finishGeneration(placeholderIds, [])
      console.error('Image suite generation error:', error)
      const errorMessage = getGenerationErrorMessage(error)
      const run: SuiteRunRecord = {
        id: `suite_${startedAt}`,
        timestamp: startedAt,
        productName: runProductName,
        marketplace,
        requestedTypes,
        status: 'request_failed',
        error: errorMessage,
      }
      setSuiteExecution({ phase: 'finished', run })
      saveSuiteRun(run)
      getHolderMessage().error(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateFromPrompt = async () => {
    if (!prompt.trim()) {
      getHolderMessage().warning('请输入图片描述')
      return
    }

    const placeholderIds = startGeneration(Array.from({ length: numImages }, () => imageType))
    const requestPrompt = `${prompt.trim()}, ${style} visual style`
    setLoading(true)

    try {
      const result = await imageGenApi.generateFromPrompt({
        prompt: requestPrompt,
        negative_prompt: negativePrompt,
        width,
        height,
        num_images: numImages,
      })

      const timestamp = Date.now()
      const newImages: GeneratedImage[] = result.data.images.map((path, index) => ({
        id: `gen_${timestamp}_${index}`,
        url: `/api/v1/static/images/file/${path}`,
        type: imageType,
        style,
        timestamp,
        status: 'done',
        width,
        height,
        skuId: selectedSku || undefined,
        productName: selectedProductName || undefined,
        prompt: prompt.trim(),
      }))

      finishGeneration(placeholderIds, newImages)
      if (newImages.length > 0) {
        getHolderMessage().success('图片生成完成')
      } else {
        getHolderMessage().error('图片生成失败')
      }
    } catch (error: unknown) {
      finishGeneration(placeholderIds, [])
      console.error('Image generation error:', error)
      getHolderMessage().error(getGenerationErrorMessage(error))
    } finally {
      setLoading(false)
    }
  }

  const handleGenerate = async () => {
    if (batchMode) {
      await handleGenerateSuite()
    } else {
      await handleGenerateFromPrompt()
    }
  }

  // Use template
  const handleUseTemplate = (type: string) => {
    setImageType(type)
    const template = promptTemplates[type]
    if (template && template.templates.length > 0) {
      setPrompt(template.templates[0].prompt)
    }
  }

  // Apply specific prompt template
  const handleApplyPromptTemplate = (templatePrompt: string) => {
    const productName = products.find(p => p.id === selectedProduct)?.name || 'product'
    setPrompt(templatePrompt.replace('{product}', productName))
  }

  // Download image
  const handleDownload = (image: GeneratedImage) => {
    if (!image.url) return
    const link = document.createElement('a')
    link.href = image.url
    link.download = `${image.type}_${image.style}_${image.timestamp}.png`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }

  // Batch download
  const handleBatchDownload = () => {
    const imagesToDownload = selectedImages.length > 0
      ? generatedImages.filter(img => selectedImages.includes(img.id) && img.status === 'done')
      : generatedImages.filter(img => img.status === 'done')

    if (imagesToDownload.length === 0) {
      getHolderMessage().warning('没有可下载的图片')
      return
    }

    imagesToDownload.forEach((img, i) => {
      setTimeout(() => handleDownload(img), i * 300)
    })
    getHolderMessage().success(`开始下载 ${imagesToDownload.length} 张图片`)
  }

  // Open preview
  const handlePreview = (image: GeneratedImage) => {
    setPreviewImage(image)
    setPreviewVisible(true)
    setCompareMode(false)
    setCompareImage(null)
  }

  // Toggle image selection
  const toggleSelect = (id: string) => {
    setSelectedImages(prev =>
      prev.includes(id) ? prev.filter(i => i !== id) : [...prev, id]
    )
  }

  // Select all / deselect all
  const toggleSelectAll = () => {
    const doneImages = generatedImages.filter(i => i.status === 'done')
    if (selectedImages.length === doneImages.length) {
      setSelectedImages([])
    } else {
      setSelectedImages(doneImages.map(i => i.id))
    }
  }

  // Delete image
  const handleDelete = (id: string) => {
    setGeneratedImages(prev => prev.filter(i => i.id !== id))
    setSelectedImages(prev => prev.filter(i => i !== id))
  }

  // Get image type label
  const getTypeLabel = (type: string) => {
    const labels: Record<string, string> = {
      main: '主图',
      scene: '场景图',
      info: '信息图',
      size: '尺寸图',
      a_plus: 'A+ 内容',
    }
    return labels[type] || type
  }

  // Get image type color
  const getTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      main: 'blue',
      scene: 'green',
      info: 'orange',
      size: 'purple',
      a_plus: 'cyan',
    }
    return colors[type] || 'default'
  }

  const flowItems = [
    { key: 'normalize', title: '参数标准化' },
    { key: 'compose', title: '提示词编排' },
    { key: 'generate', title: '图片生成' },
    { key: 'validate', title: '结果质检' },
    { key: 'finalize', title: '结果汇总' },
  ]

  const issueLabels: Record<string, string> = {
    generation_failed: '生成调用失败',
    count_mismatch: '返回数量不符',
    file_not_local: '文件路径无效',
    file_not_found: '文件不存在',
    unreadable_image: '图片无法读取',
    dimension_mismatch: '图片尺寸不符',
  }

  const formatTraceMessage = (event: ImageSuiteTraceEvent) => {
    if (event.node === 'normalize') return '参数校验与默认值填充完成'
    if (event.node === 'compose') return '各模块提示词与输出规格编排完成'
    if (event.node === 'generate' && event.status === 'success') {
      return event.message.replace('provider returned', '供应商返回').replace('images', '张图片')
    }
    if (event.node === 'validate' && event.status === 'success') return '数量、文件和尺寸校验通过'
    if (event.node === 'finalize') {
      return event.status === 'completed'
        ? '全部模块完成'
        : event.status === 'partial'
          ? '部分模块完成'
          : '全部模块失败'
    }
    return event.message
  }

  const formatIssueMessage = (issue: ImageSuiteQualityMessage) => {
    if (issue.code === 'count_mismatch') {
      const match = issue.message.match(/provider returned (\d+) of (\d+) requested images/)
      if (match) return `供应商返回 ${match[1]} 张，请求 ${match[2]} 张`
    }
    return issue.message
  }

  const renderSuiteExecutionDetails = (execution: SuiteExecution) => {
    if (execution.phase === 'running') {
      return (
        <div>
          <Alert
            showIcon
            type="info"
            message="LangGraph Agent 执行中"
            description="同步接口将在任务结束后返回真实节点轨迹；当前不伪造尚未返回的节点状态。"
          />
          <Steps
            responsive
            size="small"
            style={{ marginTop: 16 }}
            items={flowItems.map(item => ({ title: item.title, status: 'wait' }))}
          />
        </div>
      )
    }

    const { run } = execution
    const result = run.result
    if (!result) {
      return (
        <Alert
          showIcon
          type="error"
          message="请求未进入完整编排流程"
          description={run.error || '请求失败，服务端未返回执行轨迹'}
        />
      )
    }

    const failed = result.status === 'failed'
    const partial = result.status === 'partial'
    const alertType = failed ? 'error' : partial ? 'warning' : 'success'
    const alertTitle = failed ? '套图任务失败' : partial ? '套图任务部分完成' : '套图任务完成'

    return (
      <div>
        <Alert
          showIcon
          type={alertType}
          message={alertTitle}
          description={`成功 ${result.count} 张，共 ${result.module_count} 个模块`}
        />
        <Steps
          responsive
          size="small"
          current={flowItems.length - 1}
          status="finish"
          style={{ marginTop: 16 }}
          items={flowItems.map(item => ({ title: item.title }))}
        />

        <Divider style={{ margin: '16px 0 8px' }} />
        <Text strong>实际节点轨迹</Text>
        <List
          size="small"
          dataSource={result.trace || []}
          locale={{ emptyText: '服务端未返回节点轨迹' }}
          renderItem={(event, index) => (
            <List.Item>
              <div style={{ width: '100%' }}>
                <Space wrap>
                  <Tag>{index + 1}</Tag>
                  <Text strong>{flowItems.find(item => item.key === event.node)?.title || event.node}</Text>
                  {event.type && <Tag color={getTypeColor(event.type)}>{getTypeLabel(event.type)}</Tag>}
                  {event.attempt && <Text type="secondary">第 {event.attempt} 次</Text>}
                  <Tag color={event.status === 'failed' ? 'red' : event.status === 'partial' ? 'orange' : 'green'}>
                    {event.status === 'failed' ? '失败' : event.status === 'partial' ? '部分完成' : '通过'}
                  </Tag>
                  {event.will_retry && <Tag color="blue">将重试</Tag>}
                </Space>
                {(!event.issues?.length || event.message !== event.issues[0].message) && (
                  <Text type={event.status === 'failed' ? 'danger' : 'secondary'} style={{ display: 'block', marginTop: 4 }}>
                    {formatTraceMessage(event)}
                  </Text>
                )}
                {event.issues?.map((issue, issueIndex) => (
                  <Text type="danger" key={`${issue.code}_${issueIndex}`} style={{ display: 'block', marginTop: 2 }}>
                    {issueLabels[issue.code] || issue.code}：{formatIssueMessage(issue)}
                  </Text>
                ))}
              </div>
            </List.Item>
          )}
        />

        <Divider style={{ margin: '16px 0 8px' }} />
        <Text strong>模块结果</Text>
        <List
          size="small"
          dataSource={Object.values(result.images)}
          renderItem={module => (
            <List.Item>
              <div style={{ width: '100%' }}>
                <Space wrap>
                  <Tag color={getTypeColor(module.type)}>{getTypeLabel(module.type)}</Tag>
                  <Tag color={module.status === 'success' ? 'green' : 'red'}>
                    {module.status === 'success' ? '成功' : '失败'}
                  </Tag>
                  <Text type="secondary">尝试 {module.attempts} 次</Text>
                  <Text type="secondary">{module.images.length}/{module.requested_count} 张</Text>
                  <Text type="secondary">{module.width} x {module.height}</Text>
                </Space>
                {module.error && (!module.validation?.issues.length || module.error !== module.validation.issues[0].message) && (
                  <Text type="danger" style={{ display: 'block', marginTop: 4 }}>{module.error}</Text>
                )}
                {module.validation?.issues.map((issue: ImageSuiteQualityMessage, index: number) => (
                  <Text type="danger" key={`${issue.code}_${index}`} style={{ display: 'block', marginTop: 2 }}>
                    {issueLabels[issue.code] || issue.code}：{formatIssueMessage(issue)}
                  </Text>
                ))}
              </div>
            </List.Item>
          )}
        />
      </div>
    )
  }

  // CSS filter string for image editing
  // Image card component
  const ImageCard = ({ image }: { image: GeneratedImage }) => (
    <Card
      hoverable
      style={{ height: '100%' }}
      cover={
        <div
          style={{
            position: 'relative',
            padding: 8,
            background: '#fafafa',
            minHeight: 180,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {image.status === 'generating' ? (
            <div style={{ textAlign: 'center', padding: 40 }}>
              <LoadingOutlined style={{ fontSize: 32, color: token.colorPrimary }} />
              <div style={{ marginTop: 8 }}>
                <Progress percent={image.progress || 0} size="small" />
              </div>
              <Text type="secondary" style={{ fontSize: 12 }}>生成中...</Text>
            </div>
          ) : image.status === 'failed' ? (
            <div style={{ textAlign: 'center', padding: 40 }}>
              <ExclamationCircleOutlined style={{ fontSize: 32, color: token.colorError }} />
              <div style={{ marginTop: 8 }}>
                <Text type="danger">生成失败</Text>
              </div>
              {image.error && (
                <Text type="secondary" style={{ display: 'block', marginTop: 4, fontSize: 12 }}>
                  {image.error}
                </Text>
              )}
            </div>
          ) : (
            <>
              <img
                alt={`${image.type} image`}
                src={image.url}
                style={{
                  width: '100%',
                  maxHeight: 240,
                  objectFit: 'contain',
                  borderRadius: 4,
                  cursor: 'pointer',
                }}
                onClick={() => handlePreview(image)}
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = 'none'
                }}
              />
              {/* Overlay actions */}
              <div
                style={{
                  position: 'absolute',
                  top: 12,
                  right: 12,
                  display: 'flex',
                  gap: 4,
                }}
              >
                <Tooltip title="预览">
                  <Button
                    size="small"
                    icon={<EyeOutlined />}
                    onClick={(e) => { e.stopPropagation(); handlePreview(image) }}
                  />
                </Tooltip>
              </div>
              {/* Selection checkbox */}
              <div
                style={{
                  position: 'absolute',
                  top: 12,
                  left: 12,
                }}
              >
                <Checkbox
                  checked={selectedImages.includes(image.id)}
                  onChange={() => toggleSelect(image.id)}
                />
              </div>
            </>
          )}
        </div>
      }
      actions={[
        <Tooltip title="下载" key="download">
          <Button
            type="link"
            icon={<DownloadOutlined />}
            onClick={() => handleDownload(image)}
            disabled={image.status !== 'done'}
            size="small"
          />
        </Tooltip>,
        <Tooltip title="重新生成" key="regen">
          <Button
            type="link"
            icon={<ReloadOutlined />}
            onClick={handleGenerate}
            disabled={loading}
            size="small"
          />
        </Tooltip>,
        <Tooltip title="删除" key="delete">
          <Button
            type="link"
            icon={<DeleteOutlined />}
            danger
            onClick={() => handleDelete(image.id)}
            size="small"
          />
        </Tooltip>,
      ]}
    >
      <Card.Meta
        title={
          <Space>
            <Tag color={getTypeColor(image.type)}>{getTypeLabel(image.type)}</Tag>
            {image.productName && (
              <Text type="secondary" style={{ fontSize: 12 }}>{image.productName}</Text>
            )}
          </Space>
        }
        description={
          <Space direction="vertical" size={2} style={{ width: '100%' }}>
            <Space>
              <Text type="secondary" style={{ fontSize: 11 }}>
                {image.width && image.height ? `${image.width}x${image.height}` : '--'}
              </Text>
              <Text type="secondary" style={{ fontSize: 11 }}>
                {formatFileSize(image.fileSize)}
              </Text>
            </Space>
            <Text type="secondary" style={{ fontSize: 11 }}>
              {formatTime(image.timestamp)}
            </Text>
          </Space>
        }
      />
    </Card>
  )

  // Prompt suggestions dropdown
  const promptSuggestions = (
    <div style={{ width: 400, maxHeight: 400, overflow: 'auto' }}>
      {Object.entries(promptTemplates).map(([type, section]) => (
        <div key={type} style={{ marginBottom: 12 }}>
          <Text strong style={{ fontSize: 12, color: token.colorTextSecondary }}>
            {section.label}
          </Text>
          <div style={{ marginTop: 4 }}>
            {section.templates.map((tpl, i) => (
              <div
                key={i}
                style={{
                  padding: '6px 8px',
                  cursor: 'pointer',
                  borderRadius: 4,
                  marginBottom: 2,
                  fontSize: 12,
                }}
                onClick={() => handleApplyPromptTemplate(tpl.prompt)}
                onMouseEnter={(e) => {
                  (e.currentTarget as HTMLElement).style.background = token.colorBgTextHover
                }}
                onMouseLeave={(e) => {
                  (e.currentTarget as HTMLElement).style.background = 'transparent'
                }}
              >
                <Text style={{ fontSize: 12 }}>{tpl.name}</Text>
                <br />
                <Text type="secondary" style={{ fontSize: 11 }}>
                  {tpl.prompt.substring(0, 60)}...
                </Text>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )

  // Tab items
  const tabItems = [
    {
      key: 'workspace',
      label: (
        <span><ThunderboltOutlined /> 生成工作台</span>
      ),
      children: (
        <div>
          <Card
            size="small"
            style={{
              marginBottom: 16,
              borderRadius: 8,
              borderColor: token.colorBorderSecondary,
              background: token.colorBgContainer,
            }}
            styles={{ body: { padding: 18 } }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 16, alignItems: 'flex-start', flexWrap: 'wrap', marginBottom: 16 }}>
              <div style={{ minWidth: 0 }}>
                <Space align="center" wrap>
                  <ThunderboltOutlined style={{ color: token.colorPrimary, fontSize: 18 }} />
                  <Title level={5} style={{ margin: 0 }}>
                    {batchMode ? '产品套图任务台' : '自由提示词生图'}
                  </Title>
                  <Tag color={batchMode ? 'blue' : 'default'}>{batchMode ? '套图模式' : '单图模式'}</Tag>
                </Space>
                <Paragraph type="secondary" style={{ margin: '6px 0 0', maxWidth: 760 }}>
                  {batchMode
                    ? '按平台规范统一产品信息、模块和数量，生成可用于 Listing 的成套视觉素材。'
                    : '使用自由提示词、自定义尺寸和数量直接生成图片。'}
                </Paragraph>
              </div>
              <Button onClick={() => setSuiteCollapsed(v => !v)}>
                {suiteCollapsed ? '展开设置' : '收起设置'}
              </Button>
            </div>

            {!suiteCollapsed && (
              <>
                <Row gutter={[12, 12]} style={{ marginBottom: 14 }}>
                  {batchMode && (
                    <>
                      <Col xs={24} lg={8}>
                        <Text strong>目标平台</Text>
                        <Select
                          value={marketplace}
                          onChange={setMarketplace}
                          options={marketplaceOptions}
                          style={{ width: '100%', marginTop: 8 }}
                        />
                      </Col>
                      <Col xs={24} lg={8}>
                        <Text strong>全局风格</Text>
                        <Select
                          value={style}
                          onChange={setStyle}
                          style={{ width: '100%', marginTop: 8 }}
                        >
                          <Option value="modern">现代简约</Option>
                          <Option value="professional">专业商务</Option>
                          <Option value="lifestyle">生活场景</Option>
                          <Option value="minimal">极简风格</Option>
                          <Option value="elegant">优雅高端</Option>
                          <Option value="tech">科技感</Option>
                          <Option value="natural">自然清新</Option>
                        </Select>
                      </Col>
                    </>
                  )}
                  <Col xs={24} lg={batchMode ? 8 : 24}>
                    <Text strong>模式</Text>
                    <Radio.Group
                      value={batchMode ? 'suite' : 'single'}
                      onChange={e => setBatchMode(e.target.value === 'suite')}
                      style={{ width: '100%', marginTop: 8 }}
                    >
                      <Radio.Button value="suite" style={{ width: '50%', textAlign: 'center' }}>套图任务</Radio.Button>
                      <Radio.Button value="single" style={{ width: '50%', textAlign: 'center' }}>单张生成</Radio.Button>
                    </Radio.Group>
                  </Col>
                </Row>

                {batchMode && (
                  <>
                    <div style={{ marginBottom: 14 }}>
                      <Text strong>产品信息</Text>
                      <TextArea
                        placeholder="输入产品名称、材质、颜色、核心卖点、目标用户和禁忌元素。选择商品后也可以只补充差异化卖点。"
                        value={productBrief}
                        onChange={e => setProductBrief(e.target.value)}
                        rows={3}
                        style={{ marginTop: 8 }}
                      />
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                      <Space>
                        <Text strong>套图模块</Text>
                        <Tag color="blue">预计 {totalSuiteImages} 张</Tag>
                      </Space>
                      <Checkbox
                        checked={selectedSuiteModules.length === suiteModules.length}
                        indeterminate={selectedSuiteModules.length > 0 && selectedSuiteModules.length < suiteModules.length}
                        onChange={e => setBatchTypes(e.target.checked ? suiteModules.map(item => item.key) : [])}
                      >
                        全选模块
                      </Checkbox>
                    </div>

                    <Row gutter={[12, 12]}>
                  {suiteModules.map(module => {
                    const active = batchTypes.includes(module.key)
                    return (
                      <Col xs={24} sm={12} xl={8} xxl={6} key={module.key}>
                        <div
                          style={{
                            minHeight: 128,
                            padding: 14,
                            borderRadius: 8,
                            border: `1px solid ${active ? token.colorPrimary : token.colorBorderSecondary}`,
                            background: active ? token.colorPrimaryBg : token.colorFillAlter,
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                            <Checkbox
                              checked={active}
                              onChange={() => {
                                setBatchTypes(prev =>
                                  prev.includes(module.key)
                                    ? prev.filter(key => key !== module.key)
                                    : [...prev, module.key]
                                )
                              }}
                            >
                              <Text strong>{module.title}</Text>
                            </Checkbox>
                            <Tag color={getTypeColor(module.key)} style={{ margin: 0 }}>{module.size}</Tag>
                          </div>
                          <Text type="secondary" style={{ display: 'block', fontSize: 12, marginTop: 8 }}>
                            {module.subtitle}
                          </Text>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
                            <Text type="secondary" style={{ fontSize: 12 }}>生成数量</Text>
                            <Input
                              type="number"
                              min={1}
                              max={4}
                              value={moduleCounts[module.key]}
                              disabled={!active}
                              onChange={e => updateModuleCount(module.key, Number(e.target.value))}
                              style={{ width: 78 }}
                            />
                          </div>
                        </div>
                      </Col>
                    )
                  })}
                    </Row>
                  </>
                )}
              </>
            )}
          </Card>

          <Row gutter={[24, 24]}>
          {/* Left config panel */}
          <Col xs={24} xl={10}>
            <Card title="细节配置" size="small">
              <Space direction="vertical" style={{ width: '100%' }} size="middle">
                {/* Product/SKU Selector */}
                {batchMode && (
                  <div>
                    <Text strong>关联商品 (可选)</Text>
                    <Select
                      showSearch
                      placeholder="选择商品..."
                      value={selectedProduct}
                      onChange={(val) => {
                        setSelectedProduct(val)
                        setSelectedSku(null)
                      }}
                      style={{ width: '100%', marginTop: 8 }}
                      allowClear
                      loading={productLoading}
                      filterOption={(input, option) =>
                        (option?.children as unknown as string)?.toLowerCase().includes(input.toLowerCase())
                      }
                    >
                      {products.map(p => (
                        <Option key={p.id} value={p.id}>{p.name}</Option>
                      ))}
                    </Select>
                    {selectedProduct && products.find(p => p.id === selectedProduct)?.skus && (
                      <Select
                        placeholder="选择 SKU..."
                        value={selectedSku}
                        onChange={setSelectedSku}
                        style={{ width: '100%', marginTop: 8 }}
                        allowClear
                      >
                        {products.find(p => p.id === selectedProduct)?.skus?.map(s => (
                          <Option key={s.id} value={s.id}>{s.name}</Option>
                        ))}
                      </Select>
                    )}
                  </div>
                )}

                {/* Image type selection */}
                {!batchMode && (
                  <div>
                    <Text strong>图片类型</Text>
                    <div style={{ marginTop: 8 }}>
                      <Space wrap>
                        {Object.entries(promptTemplates).map(([type, section]) => (
                          <Tag
                            key={type}
                            color={imageType === type ? 'blue' : 'default'}
                            style={{ cursor: 'pointer', padding: '4px 12px' }}
                            onClick={() => handleUseTemplate(type)}
                          >
                            {section.label.replace('模板', '')}
                          </Tag>
                        ))}
                      </Space>
                    </div>
                  </div>
                )}

                <Divider style={{ margin: '4px 0' }} />

                {/* Prompt input with suggestions */}
                {!batchMode && (
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <Text strong>图片描述 (Prompt)</Text>
                      <Popover
                        content={promptSuggestions}
                        title="模板建议"
                        trigger="click"
                        placement="bottomRight"
                      >
                        <Button size="small" icon={<TagsOutlined />}>模板建议</Button>
                      </Popover>
                    </div>
                    <TextArea
                      placeholder="描述你想要生成的图片，如：modern ceramic vase, white background, professional product photography..."
                      value={prompt}
                      onChange={e => setPrompt(e.target.value)}
                      rows={4}
                      style={{ marginTop: 8 }}
                    />
                  </div>
                )}

                {/* Negative prompt */}
                <div>
                  <Text strong>负面描述 (Negative Prompt)</Text>
                  <TextArea
                    placeholder="不希望出现的内容，如：blurry, low quality, text, watermark..."
                    value={negativePrompt}
                    onChange={e => setNegativePrompt(e.target.value)}
                    rows={2}
                    style={{ marginTop: 8 }}
                  />
                </div>

                {/* Style selector */}
                {!batchMode && (
                  <div>
                    <Text strong>风格</Text>
                    <Select
                      value={style}
                      onChange={setStyle}
                      style={{ width: '100%', marginTop: 8 }}
                    >
                      <Option value="modern">现代简约</Option>
                      <Option value="professional">专业商务</Option>
                      <Option value="lifestyle">生活场景</Option>
                      <Option value="minimal">极简风格</Option>
                      <Option value="elegant">优雅高端</Option>
                      <Option value="tech">科技感</Option>
                      <Option value="natural">自然清新</Option>
                    </Select>
                  </div>
                )}

                {/* Dimensions */}
                {!batchMode && (
                  <div>
                    <Text strong>图片尺寸</Text>
                    <div style={{ marginTop: 8 }}>
                      <Select
                        placeholder="选择预设尺寸"
                        style={{ width: '100%' }}
                        onChange={(val) => {
                          const preset = dimensionPresets[val]
                          if (preset) {
                            setWidth(preset.w)
                            setHeight(preset.h)
                          }
                        }}
                      >
                        {dimensionPresets.map((p, i) => (
                          <Option key={i} value={i}>{p.label}</Option>
                        ))}
                      </Select>
                      <Space style={{ marginTop: 8 }}>
                        <Input
                          prefix="宽"
                          suffix="px"
                          type="number"
                          value={width}
                          onChange={e => setWidth(Number(e.target.value))}
                          style={{ width: 120 }}
                        />
                        <Input
                          prefix="高"
                          suffix="px"
                          type="number"
                          value={height}
                          onChange={e => setHeight(Number(e.target.value))}
                          style={{ width: 120 }}
                        />
                      </Space>
                    </div>
                  </div>
                )}

                {/* Number of images */}
                {!batchMode && (
                  <div>
                    <Text strong>生成数量</Text>
                    <Slider
                      min={1}
                      max={4}
                      value={numImages}
                      onChange={setNumImages}
                      marks={{ 1: '1', 2: '2', 3: '3', 4: '4' }}
                      style={{ marginTop: 8 }}
                    />
                  </div>
                )}

                {/* Generate button */}
                <Button
                  type="primary"
                  icon={<ThunderboltOutlined />}
                  onClick={handleGenerate}
                  loading={loading}
                  size="large"
                  block
                >
                  {batchMode ? `生成套图 (${totalSuiteImages})` : 'AI 生成图片'}
                </Button>
              </Space>
            </Card>
          </Col>

          {/* Right preview area */}
          <Col xs={24} xl={14}>
            <Card
              title={
                <Space>
                  <span>生成结果</span>
                  {generatedImages.filter(i => i.status === 'done').length > 0 && (
                    <Tag color="blue">{generatedImages.filter(i => i.status === 'done').length} 张</Tag>
                  )}
                </Space>
              }
              size="small"
              extra={
                generatedImages.length > 0 && (
                  <Space>
                    <Button
                      size="small"
                      icon={<CheckCircleOutlined />}
                      onClick={toggleSelectAll}
                    >
                      {selectedImages.length === generatedImages.filter(i => i.status === 'done').length ? '取消全选' : '全选'}
                    </Button>
                    {selectedImages.length > 0 && (
                      <Tag color="blue">已选 {selectedImages.length} 张</Tag>
                    )}
                    <Button
                      size="small"
                      icon={<ReloadOutlined />}
                      onClick={handleGenerate}
                      disabled={loading}
                    >
                      重新生成
                    </Button>
                    <Button
                      size="small"
                      icon={<DownloadOutlined />}
                      onClick={handleBatchDownload}
                    >
                      {selectedImages.length > 0 ? `下载选中 (${selectedImages.length})` : '全部下载'}
                    </Button>
                  </Space>
                )
              }
            >
              {batchMode && suiteExecution && (
                <div style={{ marginBottom: 16 }}>
                  {renderSuiteExecutionDetails(suiteExecution)}
                  <Divider style={{ margin: '16px 0' }} />
                </div>
              )}
              <Spin spinning={loading && generatedImages.length === 0}>
                {generatedImages.length > 0 ? (
                  <div>
                    <Row gutter={[12, 12]}>
                      {generatedImages.map(image => (
                        <Col xs={24} lg={12} key={image.id}>
                          <ImageCard image={image} />
                        </Col>
                      ))}
                    </Row>

                    {/* Image info panel */}
                    {generatedImages.some(i => i.status === 'done') && (
                      <>
                        <Divider style={{ margin: '12px 0' }} />
                        <Card size="small" title="图片信息" style={{ background: '#fafafa' }}>
                          <Row gutter={16}>
                            <Col span={8}>
                              <Space direction="vertical" size={2}>
                                <Text type="secondary" style={{ fontSize: 11 }}>任务模式</Text>
                                  <Text style={{ fontSize: 13 }}>{batchMode ? '商品套图' : `${width} x ${height}`}</Text>
                              </Space>
                            </Col>
                            <Col span={8}>
                              <Space direction="vertical" size={2}>
                                <Text type="secondary" style={{ fontSize: 11 }}>平台</Text>
                                <Tag color={batchMode ? 'blue' : getTypeColor(imageType)} style={{ margin: 0 }}>
                                  {batchMode ? selectedMarketplace.label : getTypeLabel(imageType)}
                                </Tag>
                              </Space>
                            </Col>
                            <Col span={8}>
                              <Space direction="vertical" size={2}>
                                <Text type="secondary" style={{ fontSize: 11 }}>风格</Text>
                                <Text style={{ fontSize: 13 }}>{style}</Text>
                              </Space>
                            </Col>
                          </Row>
                          <Row gutter={16} style={{ marginTop: 8 }}>
                            <Col span={8}>
                              <Space direction="vertical" size={2}>
                                <Text type="secondary" style={{ fontSize: 11 }}>模型</Text>
                                <Text style={{ fontSize: 13 }}>doubao-seedream-5-0</Text>
                              </Space>
                            </Col>
                            <Col span={8}>
                              <Space direction="vertical" size={2}>
                                <Text type="secondary" style={{ fontSize: 11 }}>已生成</Text>
                                <Text style={{ fontSize: 13 }}>
                                  {generatedImages.filter(i => i.status === 'done').length} 张
                                </Text>
                              </Space>
                            </Col>
                            <Col span={8}>
                              <Space direction="vertical" size={2}>
                                <Text type="secondary" style={{ fontSize: 11 }}>产品信息</Text>
                                <Text style={{ fontSize: 13 }}>
                                  {selectedProductName || productBrief.trim() || '--'}
                                </Text>
                              </Space>
                            </Col>
                          </Row>
                        </Card>
                      </>
                    )}
                  </div>
                ) : (
                  <Empty
                    image={<PictureOutlined style={{ fontSize: 64, color: token.colorTextQuaternary }} />}
                    description={
                      <div>
                        <Paragraph type="secondary">
                          {loading ? '正在生成图片...' : batchMode ? '填写产品信息并选择模块后生成套图' : '输入描述后点击"AI 生成图片"'}
                        </Paragraph>
                        <Paragraph type="secondary" style={{ fontSize: 12 }}>
                          {batchMode
                            ? '支持白底主图、生活场景、卖点信息图、尺寸规格图和 A+ 横幅'
                            : '支持自定义图片类型、尺寸、风格和每次 1-4 张'}
                        </Paragraph>
                        <Paragraph type="secondary" style={{ fontSize: 12 }}>
                          使用火山引擎 doubao-seedream 模型
                        </Paragraph>
                      </div>
                    }
                  />
                )}
              </Spin>
            </Card>
          </Col>
          </Row>
        </div>
      ),
    },
    {
      key: 'templates',
      label: (
        <span><AppstoreOutlined /> 模板库</span>
      ),
      children: (
        <div>
          {/* Template filter */}
          <div style={{ marginBottom: 16 }}>
            <Space>
              <Radio.Group value={templateFilter} onChange={e => setTemplateFilter(e.target.value)}>
                <Radio.Button value="all">全部</Radio.Button>
                {Object.entries(promptTemplates).map(([type, section]) => (
                  <Radio.Button key={type} value={type}>{section.label.replace('模板', '')}</Radio.Button>
                ))}
              </Radio.Group>
              <Input
                placeholder="搜索模板..."
                prefix={<SearchOutlined />}
                style={{ width: 200 }}
                allowClear
              />
            </Space>
          </div>

          {/* Built-in prompt templates */}
          <Card title="内置提示词模板" size="small" style={{ marginBottom: 16 }}>
            <Row gutter={[16, 16]}>
              {Object.entries(promptTemplates)
                .filter(([type]) => templateFilter === 'all' || type === templateFilter)
                .map(([type, section]) =>
                  section.templates.map((tpl, i) => (
                    <Col span={8} key={`${type}_${i}`}>
                      <Card
                        hoverable
                        size="small"
                        onClick={() => {
                          handleApplyPromptTemplate(tpl.prompt)
                          setImageType(type)
                          getHolderMessage().success(`已应用模板: ${tpl.name}`)
                        }}
                        style={{ height: '100%' }}
                      >
                        <Card.Meta
                          avatar={
                            <Avatar
                              icon={<FileImageOutlined />}
                              style={{ background: token.colorPrimaryBg }}
                            />
                          }
                          title={
                            <Space>
                              <Text style={{ fontSize: 13 }}>{tpl.name}</Text>
                              <Tag color={getTypeColor(type)} style={{ margin: 0, fontSize: 11 }}>
                                {getTypeLabel(type)}
                              </Tag>
                            </Space>
                          }
                          description={
                            <Text type="secondary" style={{ fontSize: 11 }}>
                              {tpl.prompt.substring(0, 80)}...
                            </Text>
                          }
                        />
                      </Card>
                    </Col>
                  ))
                )}
            </Row>
          </Card>

          {/* API templates (if loaded) */}
          {templates.length > 0 && (
            <Card title="自定义模板" size="small">
              <Spin spinning={templateLoading}>
                <Row gutter={[16, 16]}>
                  {templates
                    .filter(t => templateFilter === 'all' || t.type === templateFilter)
                    .map(template => (
                      <Col span={6} key={template.id}>
                        <Card
                          hoverable
                          size="small"
                          cover={
                            template.preview_url ? (
                              <div style={{ padding: 8, background: '#fafafa' }}>
                                <img
                                  src={template.preview_url}
                                  alt={template.name}
                                  style={{ width: '100%', height: 120, objectFit: 'cover', borderRadius: 4 }}
                                />
                              </div>
                            ) : (
                              <div
                                style={{
                                  height: 120,
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  background: '#fafafa',
                                }}
                              >
                                <FileImageOutlined style={{ fontSize: 32, color: token.colorTextQuaternary }} />
                              </div>
                            )
                          }
                          onClick={() => {
                            setImageType(template.type)
                            getHolderMessage().success(`已选择模板: ${template.name}`)
                          }}
                        >
                          <Card.Meta
                            title={<Text style={{ fontSize: 12 }}>{template.name}</Text>}
                            description={
                              <Space>
                                <Tag color={getTypeColor(template.type)} style={{ margin: 0, fontSize: 10 }}>
                                  {getTypeLabel(template.type)}
                                </Tag>
                                {template.is_builtin && <Tag style={{ margin: 0, fontSize: 10 }}>内置</Tag>}
                              </Space>
                            }
                          />
                        </Card>
                      </Col>
                    ))}
                </Row>
              </Spin>
            </Card>
          )}
        </div>
      ),
    },
    {
      key: 'history',
      label: (
        <span><HistoryOutlined /> 生成历史</span>
      ),
      children: (
        <div>
          {suiteRunHistory.length > 0 && (
            <>
              <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
                <Space>
                  <Text strong>套图任务</Text>
                  <Tag>{suiteRunHistory.length} 条</Tag>
                  <Button
                    size="small"
                    onClick={() => {
                      setSuiteRunHistory([])
                      localStorage.removeItem(SUITE_RUN_HISTORY_KEY)
                      getHolderMessage().success('套图任务历史已清空')
                    }}
                  >
                    清空历史
                  </Button>
                </Space>
              </div>
              <List
                size="small"
                dataSource={suiteRunHistory}
                renderItem={run => (
                  <List.Item
                    actions={[
                      <Button type="link" size="small" key="trace" onClick={() => setSelectedSuiteRun(run)}>
                        查看流程
                      </Button>,
                    ]}
                  >
                    <List.Item.Meta
                      title={
                        <Space wrap>
                          <Text>{run.productName}</Text>
                          <Tag color={run.status === 'completed' ? 'green' : run.status === 'partial' ? 'orange' : 'red'}>
                            {run.status === 'completed' ? '完成' : run.status === 'partial' ? '部分完成' : '失败'}
                          </Tag>
                        </Space>
                      }
                      description={
                        <Space wrap>
                          <Text type="secondary">{new Date(run.timestamp).toLocaleString('zh-CN')}</Text>
                          <Text type="secondary">{run.requestedTypes.map(getTypeLabel).join('、')}</Text>
                          {run.error && <Text type="danger">{run.error}</Text>}
                        </Space>
                      }
                    />
                  </List.Item>
                )}
              />
              <Divider />
            </>
          )}

          {history.length > 0 && (
            <>
              <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
                <Space>
                  <Text strong>成功图片</Text>
                  <Tag>{history.length} 张</Tag>
                  <Button
                    size="small"
                    onClick={() => {
                      setHistory([])
                      localStorage.removeItem('image_gen_history')
                      getHolderMessage().success('图片历史已清空')
                    }}
                  >
                    清空历史
                  </Button>
                </Space>
              </div>
              <List
                grid={{ gutter: 16, xs: 1, sm: 2, lg: 4 }}
                dataSource={history}
                renderItem={image => (
                  <List.Item>
                    <Card
                      hoverable
                      size="small"
                      cover={
                        <div style={{ padding: 8, background: '#fafafa' }}>
                          <img
                            src={image.url}
                            alt={image.type}
                            style={{ width: '100%', height: 120, objectFit: 'contain' }}
                            onError={(e) => {
                              (e.target as HTMLImageElement).style.display = 'none'
                            }}
                          />
                        </div>
                      }
                      actions={[
                        <Tooltip title="预览" key="preview">
                          <EyeOutlined onClick={() => handlePreview(image)} />
                        </Tooltip>,
                        <Tooltip title="使用此提示词" key="reuse">
                          <CopyOutlined onClick={() => {
                            if (!image.prompt) {
                              getHolderMessage().warning('该历史记录没有可复用的提示词')
                              return
                            }
                            const styleSuffix = image.style ? `, ${image.style} visual style` : ''
                            setPrompt(styleSuffix && image.prompt.endsWith(styleSuffix)
                              ? image.prompt.slice(0, -styleSuffix.length)
                              : image.prompt)
                            getHolderMessage().success('提示词已复制到工作台')
                          }} />
                        </Tooltip>,
                        <Tooltip title="下载" key="download">
                          <DownloadOutlined onClick={() => handleDownload(image)} />
                        </Tooltip>,
                      ]}
                    >
                      <Card.Meta
                        title={
                          <Tag color={getTypeColor(image.type)} style={{ margin: 0 }}>
                            {getTypeLabel(image.type)}
                          </Tag>
                        }
                        description={
                          <Text type="secondary" style={{ fontSize: 11 }}>
                            {new Date(image.timestamp).toLocaleString('zh-CN')}
                          </Text>
                        }
                      />
                    </Card>
                  </List.Item>
                )}
              />
            </>
          )}

          {suiteRunHistory.length === 0 && history.length === 0 && (
            <Empty
              image={<HistoryOutlined style={{ fontSize: 48, color: '#d9d9d9' }} />}
              description="暂无生成历史"
            />
          )}
        </div>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0 }}>图片工坊</Title>
        <Space>
          {selectedImages.length > 0 && (
            <Tag color="blue" style={{ padding: '4px 12px' }}>
              已选 {selectedImages.length} 张
            </Tag>
          )}
        </Space>
      </div>

      <Tabs items={tabItems} />

      {/* Preview Modal */}
      <Modal
        open={previewVisible}
        onCancel={() => {
          setPreviewVisible(false)
          setCompareMode(false)
          setCompareImage(null)
        }}
        footer={null}
        width={compareMode ? 1200 : 800}
        title={
          <Space>
            <span>图片预览</span>
            {previewImage && (
              <>
                <Tag color={getTypeColor(previewImage.type)}>{getTypeLabel(previewImage.type)}</Tag>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  {previewImage.width && previewImage.height
                    ? `${previewImage.width}x${previewImage.height}`
                    : `${width}x${height}`}
                </Text>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  {formatFileSize(previewImage.fileSize)}
                </Text>
              </>
            )}
          </Space>
        }
      >
        {previewImage && (
          <div>
            {/* Action bar */}
            <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
              <Space>
                <Button
                  icon={<CompareIcon />}
                  onClick={() => setCompareMode(!compareMode)}
                  type={compareMode ? 'primary' : 'default'}
                >
                  {compareMode ? '退出对比' : '对比模式'}
                </Button>
                {compareMode && (
                  <Select
                    placeholder="选择对比图片"
                    style={{ width: 200 }}
                    onChange={(id) => {
                      const img = generatedImages.find(i => i.id === id)
                      if (img) setCompareImage(img)
                    }}
                  >
                    {generatedImages
                      .filter(i => i.status === 'done' && i.id !== previewImage.id)
                      .map(img => (
                        <Option key={img.id} value={img.id}>
                          {getTypeLabel(img.type)} - {formatTime(img.timestamp)}
                        </Option>
                      ))}
                  </Select>
                )}
              </Space>
              <Space>
                <Button icon={<DownloadOutlined />} onClick={() => handleDownload(previewImage)}>
                  下载
                </Button>
              </Space>
            </div>

            {/* Image display */}
            {compareMode && compareImage ? (
              <Row gutter={16}>
                <Col span={12}>
                  <div style={{ textAlign: 'center' }}>
                    <Text strong>当前图片</Text>
                    <Image
                      src={previewImage.url}
                      style={{ maxHeight: 500, objectFit: 'contain' }}
                      preview={false}
                    />
                  </div>
                </Col>
                <Col span={12}>
                  <div style={{ textAlign: 'center' }}>
                    <Text strong>对比图片</Text>
                    <Image
                      src={compareImage.url}
                      style={{ maxHeight: 500, objectFit: 'contain' }}
                      preview={false}
                    />
                  </div>
                </Col>
              </Row>
            ) : (
              <div style={{ textAlign: 'center' }}>
                <Image
                  src={previewImage.url}
                  style={{ maxHeight: 600, objectFit: 'contain' }}
                  preview={false}
                />
              </div>
            )}
          </div>
        )}
      </Modal>

      <Modal
        open={selectedSuiteRun !== null}
        onCancel={() => setSelectedSuiteRun(null)}
        footer={null}
        width={800}
        title="套图任务流程"
        styles={{ body: { maxHeight: '72vh', overflowY: 'auto' } }}
      >
        {selectedSuiteRun && renderSuiteExecutionDetails({ phase: 'finished', run: selectedSuiteRun })}
      </Modal>

    </div>
  )
}

// Helper component for compare icon
const CompareIcon = () => (
  <SwapOutlined />
)

export default Images
