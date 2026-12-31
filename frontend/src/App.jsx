import { useState } from 'react'
import { isEnabled } from './features.js'
import { useChat } from './hooks/useChat.js'
import { SAMPLE_CONVERSATION } from './mocks/conversation.js'
import DemoNotice from './components/DemoNotice.jsx'
import IconRail from './components/IconRail.jsx'
import LegalNotice from './components/LegalNotice.jsx'
import SideMenu from './components/SideMenu.jsx'
import SourceModal from './components/SourceModal.jsx'
import TopBar from './components/TopBar.jsx'
import ChatbotView from './views/ChatbotView.jsx'
import ChecklistView from './views/ChecklistView.jsx'
import CompareView from './views/CompareView.jsx'
import MapView from './views/MapView.jsx'
import RiskView from './views/RiskView.jsx'
import WorkspaceView from './views/WorkspaceView.jsx'

// 전체 틀. 현재 화면, 대화, 원문 창처럼 여러 화면이 함께 쓰는 상태만 여기에 둔다.
export default function App() {
  const [currentView, setCurrentView] = useState('chatbot')
  const [openedSource, setOpenedSource] = useState(null)
  const chat = useChat(isEnabled('sampleConversation') ? SAMPLE_CONVERSATION : [])

  function navigateTo(view) {
    setCurrentView(view)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }

  // 워크스페이스나 체크리스트에서 질문하면 챗봇 화면으로 옮겨 답변을 보여 준다.
  function askInChatbot(question) {
    navigateTo('chatbot')
    chat.sendQuestion(question)
  }

  // 화면을 옮겨도 필터나 입력값이 남도록, 없애지 않고 hidden으로 숨긴다.
  return (
    <div className="app">
      <TopBar />
      <LegalNotice />
      <DemoNotice currentView={currentView} />
      <div className="app-body">
        <IconRail currentView={currentView} onNavigate={navigateTo} />
        <SideMenu currentView={currentView} onNavigate={navigateTo} />
        <div className="app-main">
          {isEnabled('workspace') && (
            <WorkspaceView
              hidden={currentView !== 'workspace'}
              isLoading={chat.isLoading}
              onAsk={askInChatbot}
              onNavigate={navigateTo}
              onOpenSource={setOpenedSource}
            />
          )}
          <ChatbotView
            hidden={currentView !== 'chatbot'}
            chat={chat}
            onOpenSource={setOpenedSource}
          />
          {isEnabled('checklist') && (
            <ChecklistView
              hidden={currentView !== 'checklist'}
              isLoading={chat.isLoading}
              onAsk={askInChatbot}
            />
          )}
          {isEnabled('map') && (
            <MapView hidden={currentView !== 'map'} onNavigate={navigateTo} />
          )}
          {isEnabled('risk') && (
            <RiskView hidden={currentView !== 'risk'} onNavigate={navigateTo} />
          )}
          {isEnabled('compare') && (
            <CompareView hidden={currentView !== 'compare'} onNavigate={navigateTo} />
          )}
        </div>
      </div>
      {openedSource && (
        <SourceModal source={openedSource} onClose={() => setOpenedSource(null)} />
      )}
    </div>
  )
}
