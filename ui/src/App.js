import React, { useState } from 'react';
import './App.css';

function App() {
  const [question, setQuestion] = useState('');
  const [source, setSource] = useState('');
  const [response, setResponse] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleQuery = async (e) => {
    e.preventDefault();
    if (!question.trim()) {
      setError('Please enter a question');
      return;
    }

    setIsLoading(true);
    setError('');
    setResponse('');

    try {
      const queryParams = new URLSearchParams({ question });
      if (source.trim()) {
        queryParams.append('source', source);
      }

      const res = await fetch(`/query?${queryParams}`);
      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }
      const data = await res.json();
      setResponse(data.response);
    } catch (err) {
      setError(`Error: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClean = async () => {
    setIsLoading(true);
    setError('');

    try {
      const res = await fetch('/clean', { method: 'POST' });
      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }
      const data = await res.json();
      setResponse(`Success: ${data.message}`);
    } catch (err) {
      setError(`Error: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>RAG Query Interface</h1>
        <p>Ask questions and get AI-powered answers from your documents</p>
      </header>

      <main className="App-main">
        <form onSubmit={handleQuery} className="query-form">
          <div className="input-group">
            <label htmlFor="question">Question:</label>
            <textarea
              id="question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Enter your question here..."
              rows={3}
              disabled={isLoading}
            />
          </div>

          <div className="input-group">
            <label htmlFor="source">Source (optional):</label>
            <input
              id="source"
              type="text"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              placeholder="Document source..."
              disabled={isLoading}
            />
          </div>

          <div className="button-group">
            <button
              type="submit"
              disabled={isLoading}
              className="query-button"
            >
              {isLoading ? 'Processing...' : 'Ask Question'}
            </button>
            <button
              type="button"
              onClick={handleClean}
              disabled={isLoading}
              className="clean-button"
            >
              Clean Collection
            </button>
          </div>
        </form>

        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {isLoading && (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <div className="loading-text">Processing your request...</div>
          </div>
        )}

        {response && !isLoading && (
          <div className="response-container">
            <h3>Response:</h3>
            <div className="response-content">
              {response}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;