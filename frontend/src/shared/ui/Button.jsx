import './Button.css';

export default function Button({
  as: Tag = 'button',
  variant = 'primary',
  size = 'md',
  className = '',
  type,
  ...rest
}) {
  const classes = ['btn', `btn--${variant}`, `btn--${size}`, className].filter(Boolean).join(' ');
  const typeProp = Tag === 'button' ? { type: type ?? 'button' } : {};
  return <Tag className={classes} {...typeProp} {...rest} />;
}