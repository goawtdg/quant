import React, { useEffect } from 'react';
import { Navigate } from 'react-router-dom';

/**
 * 受保护的路由组件
 * 检查用户是否已登录，如果未登录则重定向到登录页面
 */
const PrivateRoute = ({ children }) => {
  const token = localStorage.getItem('token');
  
  useEffect(() => {
    // 可以在这里添加token验证逻辑
  }, []);
  
  if (!token) {
    // 如果没有登录，重定向到登录页面
    return <Navigate to="/login" replace />;
  }
  
  // 已登录，渲染子组件
  return children;
};

export default PrivateRoute; 