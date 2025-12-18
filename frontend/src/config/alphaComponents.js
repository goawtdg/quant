// Alpha 策略组件配置
export const alphaComponents = {
  alpha001: {
    id: 'alpha001',
    name: 'Alpha#1',
    type: 'ALPHA',
    description: '收益率和波动率的动量策略',
    formula: '(rank(Ts_ArgMax(SignedPower(((returns < 0) ? stddev(returns, 20) : close), 2.), 5)) - 0.5)',
    parameters: [
      {
        name: 'window',
        label: '计算窗口',
        type: 'integer',
        default: 20,
        min: 5,
        max: 60,
        required: true,
        description: '计算标准差的窗口期'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  alpha002: {
    id: 'alpha002',
    name: 'Alpha#2',
    type: 'ALPHA',
    description: '成交量和收益的相关性策略',
    formula: '-1 * correlation(rank(delta(log(volume), 1)), rank((close - open) / open), 6)',
    parameters: [
      {
        name: 'correlation_window',
        label: '相关性窗口',
        type: 'integer',
        default: 6,
        min: 3,
        max: 20,
        required: true,
        description: '计算相关性的窗口期'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  alpha003: {
    id: 'alpha003',
    name: 'Alpha#3',
    type: 'ALPHA',
    description: '开盘价和成交量的相关性策略',
    formula: '-1 * correlation(rank(open), rank(volume), 10)',
    parameters: [
      {
        name: 'window',
        label: '计算窗口',
        type: 'integer',
        default: 10,
        min: 5,
        max: 30,
        required: true,
        description: '计算相关性的窗口期'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  // 新增策略模板：均线交叉策略
  moving_average_crossover: {
    id: 'moving_average_crossover',
    name: '均线交叉策略',
    type: 'TEMPLATE',
    description: '利用短期均线与长期均线的交叉信号进行交易',
    formula: '当短期均线上穿长期均线时买入，下穿时卖出',
    parameters: [
      {
        name: 'short_period',
        label: '短期均线周期',
        type: 'integer',
        default: 5,
        min: 3,
        max: 30,
        required: true,
        description: '短期移动平均线的周期'
      },
      {
        name: 'long_period',
        label: '长期均线周期',
        type: 'integer',
        default: 20,
        min: 10,
        max: 60,
        required: true,
        description: '长期移动平均线的周期'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  // 新增策略模板：动量反转策略
  momentum_reversal: {
    id: 'momentum_reversal',
    name: '动量反转策略',
    type: 'TEMPLATE',
    description: '当价格短期过度上涨或下跌时，预期其将出现反转',
    formula: '当RSI指标超买时卖出，超卖时买入',
    parameters: [
      {
        name: 'rsi_period',
        label: 'RSI周期',
        type: 'integer',
        default: 14,
        min: 7,
        max: 30,
        required: true,
        description: 'RSI指标的计算周期'
      },
      {
        name: 'overbought',
        label: '超买阈值',
        type: 'integer',
        default: 70,
        min: 60,
        max: 90,
        required: true,
        description: 'RSI超买阈值，高于此值卖出'
      },
      {
        name: 'oversold',
        label: '超卖阈值',
        type: 'integer',
        default: 30,
        min: 10,
        max: 40,
        required: true,
        description: 'RSI超卖阈值，低于此值买入'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  // 新增策略模板：波动率突破策略
  volatility_breakout: {
    id: 'volatility_breakout',
    name: '波动率突破策略',
    type: 'TEMPLATE',
    description: '基于价格波动率的突破交易策略',
    formula: '当价格突破N倍ATR通道时产生交易信号',
    parameters: [
      {
        name: 'atr_period',
        label: 'ATR周期',
        type: 'integer',
        default: 14,
        min: 7,
        max: 30,
        required: true,
        description: 'ATR指标的计算周期'
      },
      {
        name: 'multiplier',
        label: 'ATR倍数',
        type: 'number',
        default: 2.0,
        min: 1.0,
        max: 5.0,
        step: 0.1,
        required: true,
        description: 'ATR的倍数，用于设置通道宽度'
      },
      {
        name: 'lookback',
        label: '回看周期',
        type: 'integer',
        default: 20,
        min: 10,
        max: 50,
        required: true,
        description: '计算高低点的回看周期'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  alpha101: {
    id: 'alpha101',
    name: 'Alpha101基础动量',
    type: 'ALPHA',
    description: '以收盘价动量为核心的基础策略',
    formula: 'rank(close - close.shift(5))',
    parameters: [
      {
        name: 'window',
        label: '动量窗口',
        type: 'integer',
        default: 5,
        min: 2,
        max: 30,
        required: true,
        description: '计算动量的时间窗口'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  alpha102: {
    id: 'alpha102',
    name: 'Alpha102反转策略',
    type: 'ALPHA',
    description: '基于短期价格反转的策略',
    formula: '-rank(close - close.shift(3))',
    parameters: [
      {
        name: 'window',
        label: '反转窗口',
        type: 'integer',
        default: 3,
        min: 2,
        max: 10,
        required: true,
        description: '反转信号的时间窗口'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  alpha103: {
    id: 'alpha103',
    name: 'Alpha103均线突破',
    type: 'ALPHA',
    description: '短期均线上穿长期均线时买入，反之卖出',
    formula: 'cross(SMA(close, 5), SMA(close, 20))',
    parameters: [
      {
        name: 'short_period',
        label: '短期均线',
        type: 'integer',
        default: 5,
        min: 2,
        max: 20,
        required: true,
        description: '短期均线周期'
      },
      {
        name: 'long_period',
        label: '长期均线',
        type: 'integer',
        default: 20,
        min: 10,
        max: 60,
        required: true,
        description: '长期均线周期'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  },
  alpha104: {
    id: 'alpha104',
    name: 'Alpha104波动率突破',
    type: 'ALPHA',
    description: '利用ATR波动率通道进行突破交易',
    formula: 'close > highest(high, 20) + 2*ATR(14) 时买入',
    parameters: [
      {
        name: 'atr_period',
        label: 'ATR周期',
        type: 'integer',
        default: 14,
        min: 7,
        max: 30,
        required: true,
        description: 'ATR指标的计算周期'
      },
      {
        name: 'lookback',
        label: '回看周期',
        type: 'integer',
        default: 20,
        min: 10,
        max: 50,
        required: true,
        description: '高点/低点的回看周期'
      },
      {
        name: 'multiplier',
        label: 'ATR倍数',
        type: 'number',
        default: 2.0,
        min: 1.0,
        max: 5.0,
        step: 0.1,
        required: true,
        description: 'ATR的倍数'
      },
      {
        name: 'trade_amount',
        label: '交易数量',
        type: 'integer',
        default: 100,
        min: 100,
        max: 10000,
        step: 100,
        required: true,
        description: '每次交易的数量'
      }
    ]
  }
};

// Alpha 策略分类
export const alphaCategories = {
  MOMENTUM: '动量类',
  REVERSAL: '反转类',
  CORRELATION: '相关性类',
  VOLUME: '成交量类',
  VOLATILITY: '波动率类',
  TREND: '趋势类',
  PATTERN: '模式类',
  CROSS: '交叉类'
};

// Alpha 策略描述
export const alphaDescriptions = {
  alpha001: {
    category: 'MOMENTUM',
    shortDesc: '基于收益率波动的动量策略',
    longDesc: '该策略基于收益率的波动特征，当收益为负时使用波动率信号，为正时使用收盘价信号。通过对信号的排序和归一化，生成买卖信号。',
    performance: {
      sharpeRatio: 1.8,
      maxDrawdown: -0.15,
      annualReturn: 0.28,
      winRate: 0.55
    }
  },
  alpha002: {
    category: 'CORRELATION',
    shortDesc: '成交量与价格变化相关性策略',
    longDesc: '该策略通过计算成交量变化与价格变化之间的相关性来产生交易信号。当相关性为正时做空，为负时做多。',
    performance: {
      sharpeRatio: 1.5,
      maxDrawdown: -0.12,
      annualReturn: 0.22,
      winRate: 0.53
    }
  },
  alpha003: {
    category: 'CORRELATION',
    shortDesc: '开盘价与成交量相关性策略',
    longDesc: '该策略基于开盘价与成交量的相关性。当相关性为负时做多，为正时做空。这反映了市场开盘时的交投活跃度与价格走势的关系。',
    performance: {
      sharpeRatio: 1.4,
      maxDrawdown: -0.18,
      annualReturn: 0.20,
      winRate: 0.52
    }
  },
  // 新增策略描述
  moving_average_crossover: {
    category: 'CROSS',
    shortDesc: '均线金叉死叉交易策略',
    longDesc: '该策略利用短期均线与长期均线的交叉产生交易信号。当短期均线上穿长期均线时(金叉)产生买入信号，当短期均线下穿长期均线时(死叉)产生卖出信号。这是最经典的技术分析交易策略之一。',
    performance: {
      sharpeRatio: 1.2,
      maxDrawdown: -0.20,
      annualReturn: 0.18,
      winRate: 0.48
    }
  },
  momentum_reversal: {
    category: 'REVERSAL',
    shortDesc: '基于RSI的均值回归策略',
    longDesc: '该策略利用RSI指标识别超买超卖区域，在市场过度延伸时寻找反转机会。当RSI超过设定的超买阈值时卖出，低于超卖阈值时买入。适合震荡市场，不适合强趋势市场。',
    performance: {
      sharpeRatio: 1.3,
      maxDrawdown: -0.16,
      annualReturn: 0.19,
      winRate: 0.52
    }
  },
  volatility_breakout: {
    category: 'VOLATILITY',
    shortDesc: '基于ATR的波动率突破策略',
    longDesc: '该策略使用ATR指标衡量市场波动率，构建价格通道。当价格突破通道上轨时买入，突破下轨时卖出。这种策略在波动加剧的市场环境中表现良好，可以捕捉突发性行情。',
    performance: {
      sharpeRatio: 1.6,
      maxDrawdown: -0.22,
      annualReturn: 0.25,
      winRate: 0.45
    }
  }
}; 