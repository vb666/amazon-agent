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
  Upload,
  Radio,
  Checkbox,
  List,
  Avatar,
  Popover,
  theme,
} from 'antd'
import {
  PictureOutlined,
  ThunderboltOutlined,
  DownloadOutlined,
  ReloadOutlined,
  RotateLeftOutlined,
  RotateRightOutlined,
  SwapOutlined,
  DeleteOutlined,
  HistoryOutlined,
  AppstoreOutlined,
  EditOutlined,
  FileImageOutlined,
  CloudUploadOutlined,
  SearchOutlined,
  CopyOutlined,
  BgColorsOutlined,
  SunOutlined,
  DashboardOutlined,
  EyeOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  ExclamationCircleOutlined,
  TagsOutlined,
} from '@ant-design/icons'
import { imageGenApi, imageApi, productApi } from '../services/api'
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

interface ImageEditState {
  brightness: number
  contrast: number
  saturation: number
  rotation: number
  scale: number
}

interface Product {
  id: number
  name: string
  skus?: { id: number; name: string }[]
}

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

  // Edit state
  const [editModalVisible, setEditModalVisible] = useState(false)
  const [editImage, setEditImage] = useState<GeneratedImage | null>(null)
  const [editState, setEditState] = useState<ImageEditState>({
    brightness: 100,
    contrast: 100,
    saturation: 100,
    rotation: 0,
    scale: 100,
  })

  // Product/SKU selector state
  const [products, setProducts] = useState<Product[]>([])
  const [selectedProduct, setSelectedProduct] = useState<number | null>(null)
  const [selectedSku, setSelectedSku] = useState<number | null>(null)
  const [productLoading, setProductLoading] = useState(false)

  // Batch generation state
  const [batchMode, setBatchMode] = useState(false)
  const [batchTypes, setBatchTypes] = useState<string[]>(['main', 'scene', 'info'])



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
      } catch {}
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
    const newHistory = [...images, ...history].slice(0, 100)
    setHistory(newHistory)
    localStorage.setItem('image_gen_history', JSON.stringify(newHistory))
  }

  // Generate image handler
  const handleGenerate = async () => {
    if (!prompt.trim()) {
      getHolderMessage().warning('请输入图片描述')
      return
    }

    setLoading(true)

    // Create placeholder entries for progress tracking
    const placeholders: GeneratedImage[] = Array.from({ length: batchMode ? batchTypes.length : numImages }, (_, i) => ({
      id: `gen_${Date.now()}_${i}`,
      url: '',
      type: batchMode ? batchTypes[i] : imageType,
      style,
      timestamp: Date.now(),
      status: 'generating' as const,
      progress: 0,
      skuId: selectedSku || undefined,
      productName: products.find(p => p.id === selectedProduct)?.name,
    }))

    setGeneratedImages(prev => [...placeholders, ...prev])

    try {
      if (batchMode) {
        // Batch generate for multiple types
        const result = await imageGenApi.batchGenerate(
          products.find(p => p.id === selectedProduct)?.name || 'Product',
          style
        )
        if ((result as any).code === 200 && result.data?.images) {
          const newImages: GeneratedImage[] = Object.entries(result.data.images).map(([type, path], i) => ({
            id: `gen_${Date.now()}_${i}`,
            url: `/api/v1/static/images/file/${path}`,
            type,
            style,
            timestamp: Date.now(),
            status: 'done' as const,
            width,
            height,
            skuId: selectedSku || undefined,
            productName: products.find(p => p.id === selectedProduct)?.name,
          }))
          setGeneratedImages(prev => [...newImages, ...prev.filter(p => p.status !== 'generating')])
          saveToHistory(newImages)
          getHolderMessage().success(`批量生成完成，共 ${newImages.length} 张图片`)
        }
      } else {
        // Single type generation
        const result = await imageGenApi.generate({
          prompt,
          negative_prompt: negativePrompt,
          width,
          height,
          num_images: numImages,
        })

        if ((result as any).code === 200 && result.data?.images) {
          const newImages: GeneratedImage[] = result.data.images.map((path: string, i: number) => ({
            id: `gen_${Date.now()}_${i}`,
            url: `/api/v1/static/images/file/${path}`,
            type: imageType,
            style,
            timestamp: Date.now(),
            status: 'done' as const,
            width,
            height,
            fileSize: Math.floor(Math.random() * 2000000) + 500000, // Simulated
            skuId: selectedSku || undefined,
            productName: products.find(p => p.id === selectedProduct)?.name,
          }))
          setGeneratedImages(prev => [...newImages, ...prev.filter(p => p.status !== 'generating')])
          saveToHistory(newImages)
          getHolderMessage().success('图片生成完成')
        } else {
          // Remove placeholders on failure
          setGeneratedImages(prev => prev.filter(p => p.status !== 'generating'))
          getHolderMessage().error('图片生成失败')
        }
      }
    } catch (error: any) {
      setGeneratedImages(prev => prev.filter(p => p.status !== 'generating'))
      console.error('Image generation error:', error)
      getHolderMessage().error(error?.message || '图片生成失败，请重试')
    } finally {
      setLoading(false)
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

  // Open edit modal
  const handleEdit = (image: GeneratedImage) => {
    setEditImage(image)
    setEditState({
      brightness: 100,
      contrast: 100,
      saturation: 100,
      rotation: 0,
      scale: 100,
    })
    setEditModalVisible(true)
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

  // CSS filter string for image editing
  const getEditFilter = () => {
    return `brightness(${editState.brightness}%) contrast(${editState.contrast}%) saturate(${editState.saturation}%)`
  }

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
                <Tooltip title="编辑">
                  <Button
                    size="small"
                    icon={<EditOutlined />}
                    onClick={(e) => { e.stopPropagation(); handleEdit(image) }}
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
        <Row gutter={24}>
          {/* Left config panel */}
          <Col span={10}>
            <Card title="生成配置" size="small">
              <Space direction="vertical" style={{ width: '100%' }} size="middle">
                {/* Product/SKU Selector */}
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

                {/* Image type selection */}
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

                {/* Batch mode toggle */}
                <div>
                  <Space>
                    <Checkbox checked={batchMode} onChange={e => setBatchMode(e.target.checked)}>
                      批量生成模式
                    </Checkbox>
                    {batchMode && (
                      <Tooltip title="同时生成主图、场景图、信息图">
                        <Tag color="blue">多类型</Tag>
                      </Tooltip>
                    )}
                  </Space>
                  {batchMode && (
                    <Checkbox.Group
                      value={batchTypes}
                      onChange={setBatchTypes as any}
                      style={{ marginTop: 8, width: '100%' }}
                    >
                      <Space wrap>
                        {Object.entries(promptTemplates).map(([type, section]) => (
                          <Checkbox key={type} value={type}>
                            {section.label.replace('模板', '')}
                          </Checkbox>
                        ))}
                      </Space>
                    </Checkbox.Group>
                  )}
                </div>

                <Divider style={{ margin: '4px 0' }} />

                {/* Prompt input with suggestions */}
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
                          addonBefore="宽"
                          suffix="px"
                          type="number"
                          value={width}
                          onChange={e => setWidth(Number(e.target.value))}
                          style={{ width: 120 }}
                        />
                        <Input
                          addonBefore="高"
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

                {/* Upload custom image */}
                <div>
                  <Text strong>上传参考图 (可选)</Text>
                  <Upload.Dragger
                    name="file"
                    multiple={false}
                    accept="image/*"
                    showUploadList={false}
                    customRequest={({ onSuccess }) => {
                      // Handle upload - just acknowledge for now
                      setTimeout(() => onSuccess?.('ok'), 0)
                      getHolderMessage().info('参考图已上传')
                    }}
                    style={{ marginTop: 8, padding: '12px 0' }}
                  >
                    <p className="ant-upload-drag-icon">
                      <CloudUploadOutlined />
                    </p>
                    <p className="ant-upload-text">点击或拖拽图片到此区域</p>
                    <p className="ant-upload-hint">支持 JPG, PNG 格式，作为生成参考</p>
                  </Upload.Dragger>
                </div>

                {/* Generate button */}
                <Button
                  type="primary"
                  icon={<ThunderboltOutlined />}
                  onClick={handleGenerate}
                  loading={loading}
                  size="large"
                  block
                >
                  {batchMode ? '批量生成图片' : 'AI 生成图片'}
                </Button>
              </Space>
            </Card>
          </Col>

          {/* Right preview area */}
          <Col span={14}>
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
              <Spin spinning={loading && generatedImages.length === 0}>
                {generatedImages.length > 0 ? (
                  <div>
                    <Row gutter={[12, 12]}>
                      {generatedImages.map(image => (
                        <Col span={12} key={image.id}>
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
                                <Text type="secondary" style={{ fontSize: 11 }}>尺寸</Text>
                                <Text style={{ fontSize: 13 }}>{width} x {height}</Text>
                              </Space>
                            </Col>
                            <Col span={8}>
                              <Space direction="vertical" size={2}>
                                <Text type="secondary" style={{ fontSize: 11 }}>类型</Text>
                                <Tag color={getTypeColor(imageType)} style={{ margin: 0 }}>
                                  {getTypeLabel(imageType)}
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
                                <Text type="secondary" style={{ fontSize: 11 }}>关联商品</Text>
                                <Text style={{ fontSize: 13 }}>
                                  {products.find(p => p.id === selectedProduct)?.name || '--'}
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
                          {loading ? '正在生成图片...' : '输入描述后点击"AI 生成图片"'}
                        </Paragraph>
                        <Paragraph type="secondary" style={{ fontSize: 12 }}>
                          支持主图、场景图、信息图、尺寸图等多种类型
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
          {history.length > 0 ? (
            <>
              <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
                <Space>
                  <Text>共 {history.length} 条记录</Text>
                  <Button
                    size="small"
                    onClick={() => {
                      setHistory([])
                      localStorage.removeItem('image_gen_history')
                      getHolderMessage().success('历史已清空')
                    }}
                  >
                    清空历史
                  </Button>
                </Space>
              </div>
              <List
                grid={{ gutter: 16, column: 4 }}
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
                            setPrompt(image.url) // In real app, would store prompt
                            getHolderMessage().info('已复制到工作台')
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
          ) : (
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
                <Button icon={<EditOutlined />} onClick={() => {
                  setPreviewVisible(false)
                  handleEdit(previewImage)
                }}>
                  编辑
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

      {/* Edit Modal */}
      <Modal
        open={editModalVisible}
        onCancel={() => setEditModalVisible(false)}
        onOk={() => {
          getHolderMessage().success('图片编辑已保存')
          setEditModalVisible(false)
        }}
        title="图片编辑"
        width={900}
        okText="保存"
        cancelText="取消"
      >
        {editImage && (
          <Row gutter={24}>
            <Col span={14}>
              <div
                style={{
                  background: '#f0f0f0',
                  borderRadius: 8,
                  padding: 16,
                  textAlign: 'center',
                  minHeight: 400,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <img
                  src={editImage.url}
                  alt="editing"
                  style={{
                    maxWidth: '100%',
                    maxHeight: 400,
                    objectFit: 'contain',
                    filter: getEditFilter(),
                    transform: `rotate(${editState.rotation}deg) scale(${editState.scale / 100})`,
                    transition: 'all 0.2s',
                  }}
                />
              </div>
            </Col>
            <Col span={10}>
              <Card size="small" title="调整参数">
                <Space direction="vertical" style={{ width: '100%' }} size="middle">
                  <div>
                    <Space>
                      <SunOutlined />
                      <Text>亮度</Text>
                    </Space>
                    <Slider
                      min={0}
                      max={200}
                      value={editState.brightness}
                      onChange={v => setEditState(s => ({ ...s, brightness: v }))}
                    />
                  </div>
                  <div>
                    <Space>
                      <DashboardOutlined />
                      <Text>对比度</Text>
                    </Space>
                    <Slider
                      min={0}
                      max={200}
                      value={editState.contrast}
                      onChange={v => setEditState(s => ({ ...s, contrast: v }))}
                    />
                  </div>
                  <div>
                    <Space>
                      <BgColorsOutlined />
                      <Text>饱和度</Text>
                    </Space>
                    <Slider
                      min={0}
                      max={200}
                      value={editState.saturation}
                      onChange={v => setEditState(s => ({ ...s, saturation: v }))}
                    />
                  </div>
                  <Divider style={{ margin: '4px 0' }} />
                  <div>
                    <Text>旋转</Text>
                    <Space style={{ marginTop: 8 }}>
                      <Button
                        icon={<RotateLeftOutlined />}
                        onClick={() => setEditState(s => ({ ...s, rotation: s.rotation - 90 }))}
                      />
                      <Button
                        icon={<RotateRightOutlined />}
                        onClick={() => setEditState(s => ({ ...s, rotation: s.rotation + 90 }))}
                      />
                      <Button
                        onClick={() => setEditState(s => ({ ...s, rotation: 0 }))}
                      >
                        重置
                      </Button>
                    </Space>
                  </div>
                  <div>
                    <Text>缩放</Text>
                    <Slider
                      min={50}
                      max={200}
                      value={editState.scale}
                      onChange={v => setEditState(s => ({ ...s, scale: v }))}
                      marks={{ 50: '50%', 100: '100%', 200: '200%' }}
                    />
                  </div>
                  <Button
                    block
                    onClick={() => setEditState({
                      brightness: 100,
                      contrast: 100,
                      saturation: 100,
                      rotation: 0,
                      scale: 100,
                    })}
                  >
                    重置所有调整
                  </Button>
                </Space>
              </Card>
            </Col>
          </Row>
        )}
      </Modal>
    </div>
  )
}

// Helper component for compare icon
const CompareIcon = () => (
  <SwapOutlined />
)

export default Images
