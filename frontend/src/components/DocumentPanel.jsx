import { useEffect, useState } from 'react'
import Icon from './Icon.jsx'
import { fetchDocuments, uploadDocument } from '../featureApi.js'

const STATUS_LABELS = { sample: '예시', added: '전송 안 함' }

// 내 문서 업로드 영역. 지금은 고른 파일의 이름만 목록에 더하고, 파일을 전송하지 않는다.
export default function DocumentPanel() {
  const [documents, setDocuments] = useState([])

  useEffect(() => {
    let isActive = true
    fetchDocuments().then((result) => {
      if (isActive) setDocuments(result)
    })
    return () => {
      isActive = false
    }
  }, [])

  async function addFile(file) {
    if (!file) return
    const added = await uploadDocument(file)
    setDocuments((current) => [...current, added])
  }

  function handleChange(event) {
    addFile(event.target.files[0])
    event.target.value = '' // 같은 파일을 다시 골라도 change 이벤트가 나게 한다.
  }

  function handleDrop(event) {
    event.preventDefault() // 브라우저가 놓은 파일을 새로 여는 것을 막는다.
    addFile(event.dataTransfer.files[0])
  }

  return (
    <div className="document-panel">
      <div className="document-panel-intro">
        <h2 className="type-headline-md">내 문서 업로드 · 검색</h2>
        <p className="type-body-sm muted">
          준비 중인 기능입니다. 고른 파일은 이름만 표시되며, 전송하거나 답변에 사용하지 않습니다.
        </p>
      </div>

      <label
        className="dropzone"
        onDragOver={(event) => event.preventDefault()}
        onDrop={handleDrop}
      >
        <Icon name="cloud_upload" size={24} className="accent" />
        <span className="type-label-md">파일 선택 또는 드래그</span>
        <span className="type-label-sm muted">PDF, DOCX, TXT · 최대 20MB</span>
        <input
          type="file"
          className="sr-only"
          accept=".pdf,.doc,.docx,.txt"
          onChange={handleChange}
        />
      </label>

      <div className="document-list">
        <span className="type-label-sm muted">문서 목록 ({documents.length}건)</span>
        {documents.map(({ id, name, kind, status }) => (
          <div key={id} className={`document-item is-${status}`}>
            <div className="document-item-name">
              <Icon
                name={kind === 'pdf' ? 'picture_as_pdf' : 'description'}
                size={16}
                className={`document-icon-${kind}`}
              />
              <span className="type-body-sm">{name}</span>
            </div>
            <span className="document-item-status type-mono-sm">{STATUS_LABELS[status]}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
