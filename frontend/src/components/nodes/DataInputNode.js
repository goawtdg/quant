import React from 'react';
import BaseNode from './BaseNode';

const DataInputNode = (props) => {
  return (
    <BaseNode
      {...props}
      type="dataInput"
    />
  );
};

export default DataInputNode; 