import React from 'react';
import BaseNode from './BaseNode';

const OutputNode = (props) => {
  return (
    <BaseNode
      {...props}
      type="output"
    />
  );
};

export default OutputNode; 