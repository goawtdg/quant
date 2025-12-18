import React from 'react';
import BaseNode from './BaseNode';

const OperationNode = (props) => {
  return (
    <BaseNode
      {...props}
      type="operation"
    />
  );
};

export default OperationNode; 