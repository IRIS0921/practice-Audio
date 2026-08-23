import "./App.css";

const MOCK_TRANSCRIPT =
  "我在杭州东站，朋友在西湖龙翔桥地铁站，帮我们找个中间的咖啡店";

const MOCK_RECOMMENDATION =
  "建议在星巴克（湖滨银泰店）碰面，距杭州东站约 4.2 公里，距龙翔桥地铁站约 0.8 公里，两人路程差不多。";

function handleRecordClick() {
  alert("录音功能下一步实现");
}

function App() {
  return (
    <div className="app">
      <header className="app-header">
        <h1 className="app-title">语音约碰面</h1>
        <p className="app-subtitle">按住说话，帮你找个中间的碰面地点</p>
      </header>

      <main className="app-main">
        <button
          type="button"
          className="record-button"
          aria-label="按住录音"
          onClick={handleRecordClick}
        >
          <span className="record-icon" aria-hidden="true" />
          <span className="record-label">按住说话</span>
        </button>

        <section className="result-panel" aria-label="识别与推荐结果">
          <h2 className="result-heading">识别与推荐</h2>

          <div className="result-block">
            <p className="result-label">识别文字</p>
            <p className="result-text">{MOCK_TRANSCRIPT}</p>
          </div>

          <div className="result-block">
            <p className="result-label">推荐结果</p>
            <p className="result-text result-text--highlight">
              {MOCK_RECOMMENDATION}
            </p>
          </div>
        </section>

        <button type="button" className="play-button" aria-label="播放推荐语音">
          <span className="play-icon" aria-hidden="true" />
          <span>播放语音</span>
        </button>
      </main>
    </div>
  );
}

export default App;
