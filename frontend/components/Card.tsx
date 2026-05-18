import React from "react";

interface CardProps {

  title: string;

  value?: string | number;

  description?: string;

  className?: string;

  children?: React.ReactNode;
}

export default function Card({

  title,

  value,

  description,

  className = "",

  children,

}: CardProps) {

  return (

    <div
      className={`bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-2xl shadow-md hover:shadow-xl transition-all duration-300 p-6 ${className}`}
    >

      {/* TITLE */}

      <h3 className="text-sm font-medium text-gray-500 dark:text-zinc-400 mb-2">

        {title}

      </h3>

      {/* VALUE */}

      {value !== undefined && (

        <p className="text-3xl font-bold text-zinc-900 dark:text-white">

          {value}

        </p>

      )}

      {/* DESCRIPTION */}

      {description && (

        <p className="text-sm text-gray-500 dark:text-zinc-400 mt-3">

          {description}

        </p>

      )}

      {/* CUSTOM CONTENT */}

      {children && (

        <div className="mt-4">

          {children}

        </div>

      )}

    </div>
  );
}