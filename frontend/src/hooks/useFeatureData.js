import { useEffect, useState } from 'react'

// featureApi.js의 조회 함수를 화면이 처음 나타날 때 한 번 실행한다. 도착 전에는 null이다.
export function useFeatureData(fetchData) {
  const [data, setData] = useState(null)

  useEffect(() => {
    let isActive = true
    fetchData().then((result) => {
      if (isActive) setData(result)
    })
    return () => {
      isActive = false
    }
  }, [fetchData])

  return data
}
