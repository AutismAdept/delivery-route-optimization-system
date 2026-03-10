import React, { useState } from 'react';
import '../styles/AddressInput.css';

interface Props {
  onAddAddress: (address: string) => void;
  placeholder?: string;
}

export default function AddressInput({ onAddAddress, placeholder }: Props) {
  const [input, setInput] = useState('');

  const handleAdd = () => {
    if (input.trim()) {
      onAddAddress(input.trim());
      setInput('');
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleAdd();
    }
  };

  return (
    <div className="address-input">
      <input
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyPress={handleKeyPress}
        placeholder={placeholder || 'Enter address...'}
      />
      <button onClick={handleAdd}>Add</button>
    </div>
  );
}