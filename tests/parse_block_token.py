#!/usr/bin/env python3
"""
解析创建合约事件 - TokenCreated 事件解析器

此脚本用于从指定的交易中解析 TokenCreated 事件
RPC: https://rpc.core.testnet.ab.org/
Chain ID: 26888
Transaction Hash: 0xea775c131020ad1d729009a1f302516c859cb8dc10d3f122cfaca945fbfc1730
"""

from web3 import Web3
import json
from typing import Dict, Any, List

# 配置信息
RPC_URL = "https://rpc.core.testnet.ab.org/"
CHAIN_ID = 26888
TRANSACTION_HASH = "0xea775c131020ad1d729009a1f302516c859cb8dc10d3f122cfaca945fbfc1730"
CONTRACT_ADDRESS = "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512"
# 完整的 ABI - 仅包含 TokenCreated 事件相关部分
CONTRACT_ABI = [
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "_bondingCurve",
          "type": "address"
        },
        {
          "internalType": "address",
          "name": "_feeCollector",
          "type": "address"
        },
        {
          "internalType": "uint256",
          "name": "_creationFee",
          "type": "uint256"
        }
      ],
      "stateMutability": "nonpayable",
      "type": "constructor"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "owner",
          "type": "address"
        }
      ],
      "name": "OwnableInvalidOwner",
      "type": "error"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "account",
          "type": "address"
        }
      ],
      "name": "OwnableUnauthorizedAccount",
      "type": "error"
    },
    {
      "inputs": [],
      "name": "ReentrancyGuardReentrantCall",
      "type": "error"
    },
    {
      "anonymous": False,
      "inputs": [
        {
          "indexed": False,
          "internalType": "uint256",
          "name": "oldFee",
          "type": "uint256"
        },
        {
          "indexed": False,
          "internalType": "uint256",
          "name": "newFee",
          "type": "uint256"
        }
      ],
      "name": "CreationFeeUpdated",
      "type": "event"
    },
    {
      "anonymous": False,
      "inputs": [
        {
          "indexed": False,
          "internalType": "address",
          "name": "oldCollector",
          "type": "address"
        },
        {
          "indexed": False,
          "internalType": "address",
          "name": "newCollector",
          "type": "address"
        }
      ],
      "name": "FeeCollectorUpdated",
      "type": "event"
    },
    {
      "anonymous": False,
      "inputs": [
        {
          "indexed": True,
          "internalType": "address",
          "name": "previousOwner",
          "type": "address"
        },
        {
          "indexed": True,
          "internalType": "address",
          "name": "newOwner",
          "type": "address"
        }
      ],
      "name": "OwnershipTransferred",
      "type": "event"
    },
    {
      "anonymous": False,
      "inputs": [
        {
          "indexed": True,
          "internalType": "address",
          "name": "token",
          "type": "address"
        },
        {
          "indexed": True,
          "internalType": "address",
          "name": "creator",
          "type": "address"
        },
        {
          "indexed": False,
          "internalType": "string",
          "name": "name",
          "type": "string"
        },
        {
          "indexed": False,
          "internalType": "string",
          "name": "symbol",
          "type": "string"
        },
        {
          "indexed": False,
          "internalType": "string",
          "name": "description",
          "type": "string"
        },
        {
          "indexed": False,
          "internalType": "string",
          "name": "imageUrl",
          "type": "string"
        },
        {
          "indexed": False,
          "internalType": "uint256",
          "name": "timestamp",
          "type": "uint256"
        }
      ],
      "name": "TokenCreated",
      "type": "event"
    },
    {
      "inputs": [],
      "name": "INITIAL_SUPPLY",
      "outputs": [
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "name": "allTokens",
      "outputs": [
        {
          "internalType": "address",
          "name": "",
          "type": "address"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [],
      "name": "allTokensLength",
      "outputs": [
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [],
      "name": "bondingCurve",
      "outputs": [
        {
          "internalType": "contract BondingCurve",
          "name": "",
          "type": "address"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "string",
          "name": "name",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "symbol",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "description",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "imageUrl",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "website",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "twitter",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "telegram",
          "type": "string"
        }
      ],
      "name": "createToken",
      "outputs": [
        {
          "internalType": "address",
          "name": "token",
          "type": "address"
        }
      ],
      "stateMutability": "payable",
      "type": "function"
    },
    {
      "inputs": [],
      "name": "creationFee",
      "outputs": [
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "",
          "type": "address"
        },
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "name": "creatorTokens",
      "outputs": [
        {
          "internalType": "address",
          "name": "",
          "type": "address"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "amount",
          "type": "uint256"
        }
      ],
      "name": "emergencyWithdraw",
      "outputs": [],
      "stateMutability": "nonpayable",
      "type": "function"
    },
    {
      "inputs": [],
      "name": "feeCollector",
      "outputs": [
        {
          "internalType": "address",
          "name": "",
          "type": "address"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [],
      "name": "getBalance",
      "outputs": [
        {
          "internalType": "uint256",
          "name": "",
          "type": "uint256"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "offset",
          "type": "uint256"
        },
        {
          "internalType": "uint256",
          "name": "limit",
          "type": "uint256"
        }
      ],
      "name": "getLatestTokens",
      "outputs": [
        {
          "internalType": "address[]",
          "name": "",
          "type": "address[]"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "index",
          "type": "uint256"
        }
      ],
      "name": "getTokenByIndex",
      "outputs": [
        {
          "internalType": "address",
          "name": "",
          "type": "address"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "token",
          "type": "address"
        }
      ],
      "name": "getTokenInfo",
      "outputs": [
        {
          "components": [
            {
              "internalType": "address",
              "name": "tokenAddress",
              "type": "address"
            },
            {
              "internalType": "address",
              "name": "creator",
              "type": "address"
            },
            {
              "internalType": "uint256",
              "name": "createdAt",
              "type": "uint256"
            },
            {
              "internalType": "bool",
              "name": "isActive",
              "type": "bool"
            },
            {
              "internalType": "string",
              "name": "name",
              "type": "string"
            },
            {
              "internalType": "string",
              "name": "symbol",
              "type": "string"
            }
          ],
          "internalType": "struct TokenFactory.TokenInfo",
          "name": "",
          "type": "tuple"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "creator",
          "type": "address"
        }
      ],
      "name": "getTokensByCreator",
      "outputs": [
        {
          "internalType": "address[]",
          "name": "",
          "type": "address[]"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "token",
          "type": "address"
        }
      ],
      "name": "isValidToken",
      "outputs": [
        {
          "internalType": "bool",
          "name": "",
          "type": "bool"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [],
      "name": "owner",
      "outputs": [
        {
          "internalType": "address",
          "name": "",
          "type": "address"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [],
      "name": "renounceOwnership",
      "outputs": [],
      "stateMutability": "nonpayable",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "",
          "type": "address"
        }
      ],
      "name": "tokens",
      "outputs": [
        {
          "internalType": "address",
          "name": "tokenAddress",
          "type": "address"
        },
        {
          "internalType": "address",
          "name": "creator",
          "type": "address"
        },
        {
          "internalType": "uint256",
          "name": "createdAt",
          "type": "uint256"
        },
        {
          "internalType": "bool",
          "name": "isActive",
          "type": "bool"
        },
        {
          "internalType": "string",
          "name": "name",
          "type": "string"
        },
        {
          "internalType": "string",
          "name": "symbol",
          "type": "string"
        }
      ],
      "stateMutability": "view",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "newOwner",
          "type": "address"
        }
      ],
      "name": "transferOwnership",
      "outputs": [],
      "stateMutability": "nonpayable",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "uint256",
          "name": "newFee",
          "type": "uint256"
        }
      ],
      "name": "updateCreationFee",
      "outputs": [],
      "stateMutability": "nonpayable",
      "type": "function"
    },
    {
      "inputs": [
        {
          "internalType": "address",
          "name": "newCollector",
          "type": "address"
        }
      ],
      "name": "updateFeeCollector",
      "outputs": [],
      "stateMutability": "nonpayable",
      "type": "function"
    }
  ]


class TokenCreatedEventParser:
    def __init__(self, rpc_url: str, chain_id: int):
        """初始化事件解析器"""
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        self.chain_id = chain_id
        
        # 验证连接
        if not self.w3.is_connected():
            raise Exception(f"无法连接到 RPC 节点: {rpc_url}")
        
        print(f"✅ 成功连接到 RPC 节点")
        print(f"   - 链 ID: {self.w3.eth.chain_id}")
        print(f"   - 最新区块: {self.w3.eth.block_number}")
        
        # 创建事件对象用于解码
        # self.token_created_event = self.w3.eth.contract(abi=CONTRACT_ABI).events.TokenCreated
        # event = self.get_contract_events(contract_address=CONTRACT_ADDRESS, abi=CONTRACT_ABI, start_block=14310608, end_block='latest')
        # print(f"获取到 {len(event)} 个事件")


    def get_contract_events(
        self, 
        contract_address: str, 
        abi: List[Dict], 
        start_block: int, 
        end_block: int
    ) -> List[Dict]:
        """Fetch contract events for a block range."""
        try:
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(contract_address),
                abi=abi
            )
            
            # Get all events from the contract
            events = []
            for event_name in [item['name'] for item in abi if item.get('type') == 'event']:
                event_filter = getattr(contract.events, event_name).create_filter(
                    from_block=start_block,
                    to_block=end_block
                )
                print(event_name)
                event_logs = event_filter.get_all_entries()
                events.extend(event_logs)
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to fetch events for {contract_address}: {e}")
            return []

    def parse_transaction_logs(self, tx_hash: str) -> List[Dict[str, Any]]:
        """解析指定交易中的 TokenCreated 事件"""
        try:
            print(f"\n📍 正在解析交易: {tx_hash}")
            
            # 获取交易收据
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            print(f"   - 交易状态: {'成功' if tx_receipt.status == 1 else '失败'}")
            print(f"   - Gas 使用: {tx_receipt.gasUsed}")
            print(f"   - 区块号: {tx_receipt.blockNumber}")
            
            # 解析所有日志中的 TokenCreated 事件
            token_created_events = []
            
            for log in tx_receipt.logs:
                try:
                    # 尝试解码为 TokenCreated 事件
                    decoded_log = self.token_created_event.process_log(log)
                    token_created_events.append(decoded_log)
                    print(f"✅ 找到 TokenCreated 事件")
                except:
                    # 如果不是 TokenCreated 事件，跳过
                    continue
            
            if not token_created_events:
                print("❌ 在此交易中未找到 TokenCreated 事件")
                return []
            
            return token_created_events
            
        except Exception as e:
            print(f"❌ 解析交易时出错: {str(e)}")
            return []

    def format_event_data(self, event) -> Dict[str, Any]:
        """格式化事件数据"""
        return {
            "event_name": event.event,
            "transaction_hash": event.transactionHash.hex(),
            "block_number": event.blockNumber,
            "log_index": event.logIndex,
            "contract_address": event.address,
            "token_address": event.args.token,
            "creator_address": event.args.creator,
            "token_name": event.args.name,
            "token_symbol": event.args.symbol,
            "description": event.args.description,
            "image_url": event.args.imageUrl,
            "timestamp": event.args.timestamp,
            "timestamp_readable": self.timestamp_to_readable(event.args.timestamp)
        }

    def timestamp_to_readable(self, timestamp: int) -> str:
        """将时间戳转换为可读格式"""
        from datetime import datetime
        return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')

    def print_event_details(self, event_data: Dict[str, Any]):
        """打印事件详细信息"""
        print("\n" + "="*60)
        print("🎉 TOKEN CREATED 事件详情")
        print("="*60)
        print(f"📋 事件名称: {event_data['event_name']}")
        print(f"📍 交易哈希: {event_data['transaction_hash']}")
        print(f"🏗️  区块号: {event_data['block_number']}")
        print(f"📝 日志索引: {event_data['log_index']}")
        print(f"🏭 合约地址: {event_data['contract_address']}")
        print("\n" + "-"*40)
        print("🪙 TOKEN 信息:")
        print("-"*40)
        print(f"🔗 Token 地址: {event_data['token_address']}")
        print(f"👤 创建者: {event_data['creator_address']}")
        print(f"📛 Token 名称: {event_data['token_name']}")
        print(f"🏷️  Token 符号: {event_data['token_symbol']}")
        print(f"📖 描述: {event_data['description']}")
        print(f"🖼️  图片 URL: {event_data['image_url']}")
        print(f"⏰ 创建时间戳: {event_data['timestamp']}")
        print(f"🕒 创建时间: {event_data['timestamp_readable']}")
        print("="*60)


def main():
    """主函数"""
    print("🚀 开始解析 TokenCreated 事件...")
    print(f"🌐 RPC URL: {RPC_URL}")
    print(f"🆔 Chain ID: {CHAIN_ID}")
    
    try:
        # 创建解析器
        parser = TokenCreatedEventParser(RPC_URL, CHAIN_ID)
        
        # 解析指定交易
        events = parser.get_contract_events(
            contract_address=CONTRACT_ADDRESS,
            abi=CONTRACT_ABI,
            start_block=14310608,
            end_block='latest'
        )
        
        if events:
            print(f"\n🎯 共找到 {len(events)} 个 TokenCreated 事件")
            
            for i, event in enumerate(events, 1):
                print(f"\n📊 事件 #{i}:")
                formatted_data = parser.format_event_data(event)
                parser.print_event_details(formatted_data)
                
                # 将结果保存到 JSON 文件
                with open(f'token_created_event_{i}.json', 'w', encoding='utf-8') as f:
                    json.dump(formatted_data, f, ensure_ascii=False, indent=2)
                print(f"💾 事件数据已保存到: token_created_event_{i}.json")
        
        else:
            print("\n❌ 未找到任何 TokenCreated 事件")
            
    except Exception as e:
        print(f"💥 程序执行出错: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
