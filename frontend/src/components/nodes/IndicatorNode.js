import React from 'react';
import BaseNode from './BaseNode';

const IndicatorNode = (props) => {
  return (
    <BaseNode
      {...props}
      type="indicator"
    />
  );
};

export default IndicatorNode; 