import React from 'react';
import BaseNode from './BaseNode';
import { alphaComponents, alphaDescriptions } from '../../config/alphaComponents';

const AlphaNode = (props) => {
  const { data } = props;
  const alphaComponent = alphaComponents[data.alphaId];
  const alphaDescription = alphaDescriptions[data.alphaId];

  return (
    <BaseNode
      {...props}
      type="alpha"
      data={{
        ...data,
        label: alphaComponent?.name || 'Alpha 策略',
        description: `${alphaComponent?.description || ''}\n公式: ${alphaComponent?.formula || ''}`,
        category: alphaDescription?.category || '',
        performance: alphaDescription?.performance || {}
      }}
    />
  );
};

export default AlphaNode; 