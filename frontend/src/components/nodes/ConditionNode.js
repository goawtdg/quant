import React from 'react';
import BaseNode from './BaseNode';

const ConditionNode = (props) => {
  return (
    <BaseNode
      {...props}
      type="condition"
    />
  );
};

export default ConditionNode; 