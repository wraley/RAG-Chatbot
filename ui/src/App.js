import React, { useState, useEffect } from 'react';
import './App.css';

function App() {
  // initialize state
  const [question, setQuestion] = useState('');
  const [source, setSource] = useState('');
  const [response, setResponse] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [historyError, setHistoryError] = useState('');
  const [transactions, setTransactions] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyHeight, setHistoryHeight] = useState(300); // Default height in pixels
  const [isResizing, setIsResizing] = useState(false);

  const handleQuery = async (e) => {
    e.preventDefault();
    if (!question.trim()) {
      // reject empty inputs
      setError('Please enter a question');
      return;
    }

    // reset state
    setIsLoading(true);
    setError('');
    setResponse('');

    try {
      const queryParams = new URLSearchParams({ question });
      if (source.trim()) {
        queryParams.append('source', source);
      }

      // package.json defines "proxy": "http://localhost:8000"
      // so all requests not handled by react wil be forwarded to backend app
      const res = await fetch(`/query?${queryParams}`);
      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }
      const data = await res.json();
      setResponse(data.response);
      // Refresh transaction history after successful query
      fetchTransactionHistory();
    } catch (err) {
      console.error('Error invoking query API:', err);
      setError(`Error: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const fetchTransactionHistory = async () => {
    setHistoryLoading(true);
    try {
      const res = await fetch('/list');
      if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
      }
      const data = await res.json();
      setTransactions(data);
    } catch (err) {
      console.error('Error fetching transaction history:', err);
      setHistoryError(`Error: ${err.message}`);
    } finally {
      setHistoryLoading(false);
    }
  };

  // Fetch transaction history on component mount
  useEffect(() => {
    fetchTransactionHistory();
  }, []);

  // Handle resize functionality
  const handleMouseDown = (e) => {
    setIsResizing(true);
    e.preventDefault();
  };

  useEffect(() => {
    const handleMouseMove = (e) => {
      if (!isResizing) return;

      const containerRect = document.querySelector('.history-container').getBoundingClientRect();
      const newHeight = e.clientY - containerRect.top;

      // Set minimum and maximum heights
      const minHeight = 150;
      const maxHeight = window.innerHeight * 0.6;

      if (newHeight >= minHeight && newHeight <= maxHeight) {
        setHistoryHeight(newHeight);
      }
    };

    const handleMouseUp = () => {
      setIsResizing(false);
    };

    if (isResizing) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isResizing]);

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
        {/* Transaction History Section */}
        <div className="history-container" style={{ height: `${historyHeight}px` }}>
          <h3>Transaction History</h3>
          {historyError && (
          <div className="error-message">
            {historyError}
          </div>
        )}
          {historyLoading ? (
            <div className="history-loading">Loading history...</div>
          ) : (
            <div className="history-list">
              {transactions.length === 0 ? (
                <div className="no-history">No transaction history yet. Ask your first question!</div>
              ) : (
                transactions
                  .slice()
                  .reverse() // Show most recent first
                  .map((transaction, index) => (
                    <div key={transaction.id || index} className="history-item">
                      <div className="history-timestamp">
                        {new Date(transaction.timestamp).toLocaleString()}
                      </div>
                      <div className="history-question">
                        <strong>Q:</strong> {transaction.question}
                      </div>
                      <div className="history-response">
                        <strong>A:</strong> {transaction.response}
                      </div>
                    </div>
                  ))
              )}
            </div>
          )}
          {/* Resize handle */}
          <div
            className="resize-handle"
            onMouseDown={handleMouseDown}
            style={{ cursor: isResizing ? 'row-resize' : 'se-resize' }}
          >
            <div className="resize-icon">⋰</div>
          </div>
        </div>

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