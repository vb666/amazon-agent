import { useState, useRef, useEffect, ImgHTMLAttributes } from 'react'
import { Skeleton } from 'antd'

interface LazyImageProps extends Omit<ImgHTMLAttributes<HTMLImageElement>, 'loading'> {
  /** Placeholder shown while the image is loading */
  skeletonWidth?: number | string
  skeletonHeight?: number | string
}

/**
 * Image component with native lazy loading and a skeleton placeholder.
 * Falls back to a skeleton spinner until the image is loaded.
 */
export default function LazyImage({
  src,
  alt,
  skeletonWidth = '100%',
  skeletonHeight = 200,
  style,
  ...rest
}: LazyImageProps) {
  const [loaded, setLoaded] = useState(false)
  const [error, setError] = useState(false)
  const imgRef = useRef<HTMLImageElement>(null)

  // Reset state when src changes
  useEffect(() => {
    setLoaded(false)
    setError(false)
  }, [src])

  // If already cached by the browser, mark loaded immediately
  useEffect(() => {
    if (imgRef.current?.complete && imgRef.current.naturalWidth > 0) {
      setLoaded(true)
    }
  }, [src])

  if (error) {
    return (
      <div
        style={{
          width: skeletonWidth,
          height: skeletonHeight,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: '#f5f5f5',
          borderRadius: 4,
          color: '#bbb',
          fontSize: 12,
          ...style,
        }}
      >
        {alt || 'Image unavailable'}
      </div>
    )
  }

  return (
    <>
      {!loaded && (
        <Skeleton.Image
          active
          style={{
            width: skeletonWidth,
            height: skeletonHeight,
            borderRadius: 4,
            ...style,
          }}
        />
      )}
      <img
        ref={imgRef}
        src={src}
        alt={alt}
        loading="lazy"
        decoding="async"
        onLoad={() => setLoaded(true)}
        onError={() => setError(true)}
        style={{
          display: loaded ? 'block' : 'none',
          maxWidth: '100%',
          ...style,
        }}
        {...rest}
      />
    </>
  )
}
