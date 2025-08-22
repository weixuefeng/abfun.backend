# Pump X Layer Backend API 🚀

A comprehensive FastAPI backend for the Pump X Layer meme token platform, providing real-time blockchain synchronization, trading APIs, and WebSocket feeds.

## 🌟 Features

### Core Functionality
- **Real-time blockchain event synchronization** with OKX X Layer
- **RESTful APIs** for tokens, transactions, and statistics
- **WebSocket support** for live price feeds and trading notifications
- **Bonding curve integration** for token pricing and trading quotes
- **Comprehensive database models** with PostgreSQL and Redis caching
- **Rate limiting** and security middleware
- **Automated testing** and documentation

### API Endpoints

#### Tokens (`/api/v1/tokens`)
- `GET /` - Get paginated tokens list with filtering
- `GET /{token_address}` - Get detailed token information
- `GET /{token_address}/price` - Get current price and 24h stats
- `GET /{token_address}/holders` - Get token holders list
- `GET /{token_address}/chart` - Get price history for charting

#### Transactions (`/api/v1/transactions`)
- `GET /` - Get paginated transactions with filtering

#### Trading (`/api/v1/trading`)
- `POST /quote/buy` - Get buy trade quote
- `POST /quote/sell` - Get sell trade quote

#### Statistics (`/api/v1/stats`)
- `GET /platform` - Get platform-wide statistics
- `GET /token/{token_address}` - Get token-specific statistics

#### WebSocket (`/api/v1/ws`)
- `WebSocket /live` - Real-time updates and notifications
- `GET /stats` - WebSocket connection statistics

## 🛠️ Tech Stack

- **Framework**: FastAPI 0.104.1
- **Database**: PostgreSQL with SQLAlchemy async
- **Cache**: Redis
- **Blockchain**: Web3.py for OKX X Layer integration
- **WebSocket**: Native FastAPI WebSocket support
- **Authentication**: JWT (planned)
- **Rate Limiting**: SlowAPI
- **Documentation**: Auto-generated OpenAPI/Swagger

## 📋 Prerequisites

- Python 3.9+
- PostgreSQL 13+
- Redis 6+
- OKX X Layer RPC access

## 🚀 Quick Start

### 1. Environment Setup

```bash
# Clone repository
git clone <repository-url>
cd pump-evm/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit environment variables
nano .env
```

**Required Environment Variables:**
```bash
# Database
DATABASE_URL=postgresql+asyncpg://pump_user:pump_password@localhost:5432/pump_xlayer

# Redis
REDIS_URL=redis://localhost:6379/0

# Blockchain
XLAYER_MAINNET_RPC_URL=https://rpc.xlayer.tech
XLAYER_TESTNET_RPC_URL=https://testrpc.xlayer.tech
USE_TESTNET=true

# Smart Contracts (update after deployment)
TOKEN_FACTORY_ADDRESS=0x...
BONDING_CURVE_ADDRESS=0x...
FEE_COLLECTOR_ADDRESS=0x...

# Server Operations
SERVER_PRIVATE_KEY=your_private_key_here
DEPLOYER_ADDRESS=0x...

# API Security
SECRET_KEY=your_super_secret_key_change_in_production
```

### 3. Database Setup

```bash
# Start PostgreSQL and Redis
sudo systemctl start postgresql redis

# Create database
sudo -u postgres createdb pump_xlayer
sudo -u postgres createuser pump_user

# The application will create tables automatically on startup
```

### 4. Run Development Server

```bash
# Start the API server
python -m app.main

# Or with uvicorn directly
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at:
- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 📖 API Documentation

### Authentication
Currently, most endpoints are publicly accessible with rate limiting. JWT authentication will be added for user-specific features.

### Rate Limits
- **General endpoints**: 30-60 requests/minute
- **Price feeds**: 100 requests/minute  
- **Statistics**: 10-30 requests/minute
- **WebSocket**: 1000 connections max

### Response Format
All API responses follow this structure:
```json
{
  "success": true,
  "data": {...},
  "timestamp": "2024-08-21T10:00:00Z"
}
```

Error responses:
```json
{
  "success": false,
  "error": "Error message",
  "status_code": 400,
  "timestamp": "2024-08-21T10:00:00Z"
}
```

## 🔌 WebSocket Usage

### Connect to WebSocket
```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/live');

ws.onopen = () => {
  console.log('Connected to Pump X Layer API');
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('Received:', message);
};
```

### Subscribe to Token Updates
```javascript
// Subscribe to token price updates
ws.send('subscribe:0x1234567890abcdef...');

// Unsubscribe
ws.send('unsubscribe:0x1234567890abcdef...');

// Ping
ws.send('ping');
```

### Message Types
- `welcome` - Connection established
- `price_update` - Token price changed
- `new_trade` - New buy/sell transaction
- `new_token` - New token created
- `token_graduation` - Token reached graduation

## 📊 Database Schema

### Core Tables
- **tokens** - Token metadata and statistics
- **transactions** - Buy/sell transaction records
- **token_holders** - Token holder balances and stats
- **price_history** - Historical price data (OHLCV)
- **event_logs** - Blockchain event processing logs
- **users** - User profiles (optional)
- **system_metrics** - Platform statistics

### Indexes
Optimized indexes for:
- Token address lookups
- Transaction filtering by user/token
- Time-based queries for statistics
- Price history retrieval

## 🔧 Development

### Project Structure
```
backend/
├── app/
│   ├── api/           # API route handlers
│   │   └── endpoints/ # Individual endpoint modules
│   ├── core/          # Core configuration
│   ├── db/            # Database connection
│   ├── models/        # SQLAlchemy models
│   ├── schemas/       # Pydantic schemas
│   ├── services/      # Background services
│   ├── utils/         # Utility functions
│   └── main.py        # FastAPI application
├── tests/             # Test files
├── requirements.txt   # Dependencies
├── .env.example       # Environment template
└── README.md          # This file
```

### Running Tests
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_tokens.py -v
```

### Code Quality
```bash
# Format code
black app/ tests/

# Check types
mypy app/

# Lint code  
flake8 app/ tests/
```

## 🔄 Blockchain Integration

### Event Listening
The backend automatically synchronizes with OKX X Layer by:
1. **Monitoring smart contracts** for TokenCreated, Buy, Sell, TokenGraduated events
2. **Processing events** in batches to avoid RPC rate limits
3. **Updating database** with new tokens, transactions, and price data
4. **Broadcasting updates** via WebSocket to connected clients

### Supported Networks
- **OKX X Layer Mainnet** (Chain ID: 196)
- **OKX X Layer Testnet** (Chain ID: 195)

### Contract Integration
- **TokenFactory**: Token creation events
- **BondingCurve**: Trading events and price updates
- **PumpToken**: Token metadata and graduation status

## 🚀 Deployment

### Docker Deployment
```bash
# Build image
docker build -t pump-xlayer-api .

# Run with docker-compose
docker-compose up -d
```

### Production Considerations
1. **Environment Variables**: Use secure values for production
2. **Database**: Set up connection pooling and read replicas
3. **Redis**: Configure persistence and clustering
4. **Load Balancing**: Use nginx or similar for multiple instances
5. **Monitoring**: Set up logging, metrics, and alerting
6. **Security**: Configure HTTPS, rate limiting, and CORS properly

## 📈 Performance

### Optimizations
- **Database connection pooling** (20 connections + 30 overflow)
- **Redis caching** for frequent queries
- **Async/await** throughout for non-blocking I/O
- **Batch processing** for blockchain events
- **Efficient database indexes** for common queries

### Monitoring
- **Health check endpoint** at `/health`
- **WebSocket statistics** at `/api/v1/ws/stats`
- **Database query logging** in debug mode
- **Event processing metrics** in logs

## 🔒 Security

### Current Measures
- **Rate limiting** on all endpoints
- **Input validation** with Pydantic schemas
- **SQL injection protection** via SQLAlchemy
- **CORS configuration** for frontend integration
- **Error handling** to prevent information leakage

### Planned Security Features
- JWT authentication for user accounts
- API key authentication for third-party access
- Request signing for sensitive operations
- Audit logging for all transactions

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guide
- Add type hints for all functions
- Write tests for new features
- Update documentation for API changes
- Use conventional commit messages

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Troubleshooting

### Common Issues

**Database Connection Error**
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Check connection string
psql $DATABASE_URL
```

**Redis Connection Error**
```bash
# Check Redis status
sudo systemctl status redis

# Test Redis connection
redis-cli ping
```

**Blockchain Connection Error**
- Verify RPC URL is accessible
- Check network configuration (mainnet vs testnet)
- Ensure contract addresses are deployed

**Event Listener Not Working**
- Verify smart contract addresses in environment
- Check RPC rate limits
- Review event processing logs

### Debugging
```bash
# Enable debug mode
export DEBUG=true

# Check logs
tail -f logs/pump_api.log

# Monitor database queries
export DATABASE_ECHO=true
```

---

## 🚀 Ready to Launch!

The backend API is fully functional and ready to power the Pump X Layer frontend. For questions or support, please open an issue or contact the development team.

**Next Steps:**
1. Deploy smart contracts to get real contract addresses
2. Set up production database and Redis
3. Configure monitoring and alerting
4. Start building the frontend application!

Happy coding! 🚀✨
